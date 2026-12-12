from hashlib import sha256
import json
from pathlib import PurePosixPath

import pandas as pd
import streamlit as st

from src.data_loader import load_data
from src.dataset_upload import normalize_dataset, read_csv, suggest_columns


_SOURCE = "warehouse_dataset_source"
_UPLOADER = "warehouse_csv_upload"
_UPLOAD_STATE = "warehouse_csv_data"
_FREQUENCY_OPTIONS = {"Detect automatically": None, "Daily": "D", "Weekly (ends Sunday)": "W-SUN", "Monthly": "MS"}
_OPTIONAL_FIELDS = {
    "product_id": "Product or SKU",
    "store_id": "Warehouse or store",
    "price": "Unit price",
    "promotion": "Promotion flag",
    "current_stock": "Current stock",
    "lead_time_days": "Lead time in days",
}


def _demo_dataset() -> tuple[pd.DataFrame, str, str, str]:
    return load_data(), "Built-in demo", "D", "demo"


def _clear_upload() -> None:
    if st.session_state.get(_UPLOADER) is None:
        st.session_state.pop(_UPLOAD_STATE, None)


def _column_picker(label, field, columns, suggestions, key):
    return st.selectbox(
        label,
        columns,
        index=columns.index(suggestions.get(field)),
        format_func=lambda column: "Select column" if column is None else column,
        key=f"{key}_{field}",
    )


def _render_mapping(record) -> None:
    columns = [None, *record["raw"].columns]
    suggestions = record["suggestions"]
    key = record["digest"][:16]
    date_mode = st.selectbox(
        "Date fields",
        ["Date column", "Year and month columns"],
        index=int("date" not in suggestions and {"year", "month"} <= suggestions.keys()),
        key=f"warehouse_date_mode_{key}",
    )
    with st.form(f"warehouse_csv_mapping_{key}"):
        if date_mode == "Date column":
            mapping = {"date": _column_picker("Date column", "date", columns, suggestions, key)}
            date_format = st.text_input(
                "Date format (optional)",
                placeholder="%d/%m/%Y",
                help="Leave blank to detect the format, or enter a Python date format such as %d/%m/%Y.",
            ).strip()
        else:
            mapping = {
                field: _column_picker(f"{field.title()} column", field, columns, suggestions, key)
                for field in ("year", "month")
            }
            date_format = ""

        mapping["demand"] = _column_picker("Demand or sales column", "demand", columns, suggestions, key)
        frequency = _FREQUENCY_OPTIONS[st.selectbox("Reporting period", list(_FREQUENCY_OPTIONS))]
        with st.expander("Optional columns"):
            for field, label in _OPTIONAL_FIELDS.items():
                mapping[field] = _column_picker(label, field, columns, suggestions, key)

        submitted = st.form_submit_button("Use this dataset")

    if submitted:
        mapped_columns = {field: column for field, column in mapping.items() if column is not None}
        try:
            frame, resolved_frequency, warnings = normalize_dataset(
                record["raw"], mapped_columns, frequency, date_format,
            )
        except ValueError as exc:
            record["applied"] = None
            record["mapping_error"] = str(exc)
        else:
            settings = json.dumps([record["digest"], mapped_columns, resolved_frequency, date_format], sort_keys=True)
            dataset_id = sha256(settings.encode()).hexdigest()
            record["applied"] = (frame, record["name"], resolved_frequency, dataset_id, warnings)
            record["mapping_error"] = None
        st.session_state[_UPLOAD_STATE] = record


def select_dataset() -> tuple[pd.DataFrame, str, str, str]:
    """Render uploader controls and return the active session's warehouse dataset."""
    with st.sidebar:
        st.subheader("Dataset")
        source = st.radio("Data source", ["Built-in demo", "Upload CSV"], key=_SOURCE, horizontal=True)
        if source == "Built-in demo":
            return _demo_dataset()

        uploaded = st.file_uploader("Warehouse data CSV", type="csv", key=_UPLOADER, on_change=_clear_upload)
        record = st.session_state.get(_UPLOAD_STATE)
        if uploaded is not None:
            contents = uploaded.getvalue()
            digest = sha256(contents).hexdigest()
            name = PurePosixPath(uploaded.name.replace("\\", "/")).name
            if record is None or (record["digest"], record["name"]) != (digest, name):
                record = {"digest": digest, "name": name, "applied": None, "parse_error": None, "mapping_error": None}
                try:
                    record["raw"] = read_csv(contents)
                except ValueError as exc:
                    record["parse_error"] = str(exc)
                else:
                    record["suggestions"] = suggest_columns(record["raw"].columns)
                st.session_state[_UPLOAD_STATE] = record

        if record is None:
            st.caption("Upload a CSV to analyze your own warehouse data.")
            return _demo_dataset()
        if record["parse_error"]:
            st.error(record["parse_error"])
            return _demo_dataset()

        st.text(f"{record['name']} ({len(record['raw']):,} CSV rows)")
        _render_mapping(record)
        if record["mapping_error"]:
            st.error(record["mapping_error"])
        if record["applied"] is None:
            st.caption("The demo remains active until you apply a valid column mapping.")
            return _demo_dataset()

        frame, name, frequency, dataset_id, warnings = record["applied"]
        for warning in warnings:
            st.warning(warning)
        return frame, name, frequency, dataset_id
