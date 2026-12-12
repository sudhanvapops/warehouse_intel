import calendar
import csv
import re
from collections.abc import Iterable
from io import BytesIO

import numpy as np
import pandas as pd


_COLUMN_ALIASES = {
    "date": ("date", "sales date", "order date", "transaction date", "timestamp", "report date", "week", "week start", "month start", "period"),
    "year": ("year", "calendar year", "fiscal year"),
    "month": ("month", "month number", "month name", "calendar month", "fiscal month"),
    "demand": ("demand", "units sold", "order demand", "sales", "quantity sold", "warehouse sales", "retail sales", "quantity", "units", "volume", "target"),
    "product_id": ("product id", "sku id", "sku", "product code", "item code", "item id", "unique id", "product", "item", "product name", "item description"),
    "store_id": ("store id", "warehouse id", "location id", "warehouse", "store", "location", "distribution center", "depot", "region"),
    "price": ("price", "unit price", "sales price", "retail price", "selling price"),
    "promotion": ("promotion", "promotion flag", "promo", "promo flag", "is promotion", "on promotion"),
    "current_stock": ("current stock", "inventory level", "stock level", "units on hand", "qty on hand", "available stock", "stock", "inventory"),
    "lead_time_days": ("lead time days", "supplier lead time days", "lead time", "supplier lead time", "delivery days"),
}

_FREQUENCIES = ("D", "W-SUN", "MS")
_OPTIONAL_AGGREGATIONS = {"price": "mean", "promotion": "max", "current_stock": "last", "lead_time_days": "mean"}
_MONTH_NUMBERS = {
    name.lower(): index
    for names in (calendar.month_name, calendar.month_abbr)
    for index, name in enumerate(names)
    if name
}


def read_csv(contents: bytes) -> pd.DataFrame:
    """Read warehouse CSV values as text so item and location codes retain leading zeros."""
    if not contents:
        raise ValueError("The CSV is empty.")

    encodings = ("utf-16",) if contents.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp1252")
    for encoding in encodings:
        sample = contents[:16384].decode(encoding, errors="ignore")
        try:
            separator = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
        except csv.Error:
            separator = ","
        try:
            frame = pd.read_csv(
                BytesIO(contents), sep=separator, encoding=encoding, dtype="string", keep_default_na=False,
            )
        except UnicodeDecodeError:
            continue
        except (pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
            raise ValueError("The CSV could not be read. Check that its header and rows use the same delimiter.") from exc

        if frame.empty or len(frame.columns) < 2:
            raise ValueError("Include a header, at least two columns, and at least one data row.")
        return frame

    raise ValueError("The CSV text encoding could not be read. Save the file as UTF-8 CSV and try again.")


def suggest_columns(columns: Iterable[str]) -> dict[str, str]:
    aliases = {re.sub(r"[^a-z0-9]", "", column.lower()): column for column in columns}
    suggestions = {}
    for field, candidates in _COLUMN_ALIASES.items():
        for name in candidates:
            normalized = name.replace(" ", "")
            if normalized in aliases:
                suggestions[field] = aliases[normalized]
                break
    return suggestions


def _parse_number(values: pd.Series) -> pd.Series:
    text = values.str.strip().str.replace(r"^\((.*)\)$", r"-\1", regex=True)
    has_thousands = text.str.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?").fillna(False)
    text = text.mask(has_thousands, text.str.replace(",", "", regex=False))
    decimal_comma = text.str.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:\.\d{3})+),\d+").fillna(False)
    text = text.mask(decimal_comma, text.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    return pd.to_numeric(text, errors="coerce").replace([np.inf, -np.inf], np.nan)


def _parse_dates(raw: pd.DataFrame, mapping: dict[str, str], date_format: str) -> pd.Series:
    if "date" in mapping:
        date_text = raw[mapping["date"]].str.strip()
        return pd.to_datetime(date_text, format=date_format or "mixed", errors="coerce", utc=True).dt.tz_localize(None)

    years = _parse_number(raw[mapping["year"]])
    month_text = raw[mapping["month"]].str.strip()
    months = _parse_number(month_text).fillna(month_text.str.lower().map(_MONTH_NUMBERS))
    years = years.where(years.mod(1).eq(0) & years.between(1, 9999)).astype("Int64")
    months = months.where(months.mod(1).eq(0) & months.between(1, 12)).astype("Int64")
    dates = years.astype("string").str.zfill(4) + "-" + months.astype("string").str.zfill(2)
    return pd.to_datetime(dates, format="%Y-%m", errors="coerce")


def _infer_frequency(dates: pd.Series, split_date: bool) -> str:
    if split_date:
        return "MS"

    unique_dates = pd.DatetimeIndex(dates.dt.normalize().unique()).sort_values()
    if len(unique_dates) < 2:
        return "D"

    gaps = np.diff(unique_dates).astype("timedelta64[D]")
    monthly_aligned = (
        unique_dates.is_month_start.all() or unique_dates.is_month_end.all() or unique_dates.day.nunique() == 1
    )
    if monthly_aligned and (gaps >= np.timedelta64(28, "D")).all():
        return "MS"
    if unique_dates.day_of_week.nunique() == 1:
        return "W-SUN"
    return "D"


def normalize_dataset(
    raw: pd.DataFrame,
    mapping: dict[str, str],
    frequency: str | None = None,
    date_format: str = "",
) -> tuple[pd.DataFrame, str, list[str]]:
    """Map an uploaded warehouse file and summarize rows in their reporting periods."""
    if "demand" not in mapping or not ("date" in mapping or {"year", "month"} <= mapping.keys()):
        raise ValueError("Select a demand column and either a date column or separate year and month columns.")
    if not set(mapping.values()) <= set(raw.columns):
        raise ValueError("One or more mapped columns are missing from the CSV.")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Assign a different CSV column to each selected field.")
    if frequency is not None and frequency not in _FREQUENCIES:
        raise ValueError("Select a daily, weekly, or monthly reporting period.")

    dates = _parse_dates(raw, mapping, date_format)
    demand = _parse_number(raw[mapping["demand"]])
    if not dates.notna().any():
        raise ValueError("The selected date fields contain no valid dates. Check the column mapping and date format.")
    if not demand.notna().any():
        raise ValueError("The selected demand column contains no numeric values.")

    valid = dates.notna() & demand.notna()
    if not valid.any():
        raise ValueError("No row has both a valid date and numeric demand.")
    frame = pd.DataFrame({"date": dates[valid], "demand": demand[valid].astype(float)})

    warnings = []
    omitted = len(raw) - len(frame)
    if omitted:
        warnings.append(f"Skipped {omitted:,} rows with a missing or invalid date or demand value.")

    for field, fallback in (("product_id", "All products"), ("store_id", "All locations")):
        if field in mapping:
            values = raw.loc[valid, mapping[field]].str.strip()
            frame[field] = values.mask(values.eq("")).fillna(fallback)
        else:
            frame[field] = fallback

    aggregations = {"demand": "sum"}
    omitted_fields = []
    for field, aggregation in _OPTIONAL_AGGREGATIONS.items():
        if field not in mapping:
            continue
        text = raw.loc[valid, mapping[field]].str.strip()
        if field == "promotion":
            text = text.str.lower().replace({"yes": "1", "true": "1", "y": "1", "no": "0", "false": "0", "n": "0"})
        values = _parse_number(text)
        values = values.where(values >= 0)
        if field == "promotion":
            values = values.gt(0).astype("Int64")
        if values.notna().any():
            frame[field] = values.astype(float)
            aggregations[field] = aggregation
        else:
            omitted_fields.append(mapping[field])
    if omitted_fields:
        warnings.append(f"Ignored optional columns without usable values ({', '.join(omitted_fields)}).")

    frequency = frequency or _infer_frequency(frame["date"], "date" not in mapping)
    if "current_stock" in frame:
        frame.sort_values("date", kind="stable", inplace=True)
    if frequency == "MS":
        frame["date"] = frame["date"].dt.to_period("M").dt.start_time
    elif frequency == "W-SUN":
        frame["date"] = frame["date"].dt.to_period("W-SUN").dt.end_time.dt.normalize()
    else:
        frame["date"] = frame["date"].dt.normalize()

    keys = ["date", "product_id", "store_id"]
    grouped = frame.groupby(keys, as_index=False).agg(aggregations)
    if not np.isfinite(grouped["demand"]).all():
        raise ValueError("Demand totals are too large to analyze. Check the demand column or use a finer reporting period.")
    return grouped[frame.columns], frequency, warnings
