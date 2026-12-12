import pandas as pd
import numpy as np


def compute_inventory_metrics(df: pd.DataFrame, service_level_z: float = 1.65, *,
                              frequency: str = "D", simulated: bool = True) -> pd.DataFrame:
    """
    Compute per-product inventory KPIs.
    service_level_z=1.65 → ~95% service level (assumption documented).
    """
    if not {"current_stock", "lead_time_days"}.issubset(df.columns):
        return pd.DataFrame()

    if simulated:
        grp = df.groupby("product_id")
        avg_demand = grp["demand"].mean()
        std_demand = grp["demand"].std().fillna(0)
        lead_time = grp["lead_time_days"].mean()
        current_stock = grp["current_stock"].mean().round()
    else:
        latest = df.sort_values("date").drop_duplicates(["product_id", "store_id"], keep="last")
        valid = latest["current_stock"].ge(0) & latest["lead_time_days"].ge(0)
        covered = valid.groupby(latest["product_id"]).all()
        covered = covered[covered].index
        if covered.empty:
            return pd.DataFrame()

        snapshots = latest[latest["product_id"].isin(covered)].groupby("product_id")
        current_stock = snapshots["current_stock"].sum().round()
        lead_time = snapshots["lead_time_days"].mean()
        period_demand = df[df["product_id"].isin(covered)].groupby(["product_id", "date"])["demand"].sum()
        period_days = {"D": 1, "W-SUN": 7, "MS": 30.4375}[frequency]
        avg_demand = period_demand.groupby(level="product_id").mean().clip(lower=0) / period_days
        std_demand = period_demand.groupby(level="product_id").std().fillna(0) / np.sqrt(period_days)

    safety_stock = (service_level_z * std_demand * np.sqrt(lead_time)).round()
    rop = (avg_demand * lead_time + safety_stock).round()

    result = pd.DataFrame({
        "product_id": avg_demand.index,
        "avg_daily_demand": avg_demand.values.round(1),
        "demand_std": std_demand.values.round(1),
        "lead_time_days": lead_time.values.round(1),
        "current_stock": current_stock.values,
        "safety_stock": safety_stock.values,
        "reorder_point": rop.values,
    })

    result["status"] = result.apply(
        lambda r: "🔴 Reorder Required" if r.current_stock <= r.reorder_point else "🟢 Sufficient",
        axis=1,
    )
    result["stock_gap"] = (result["reorder_point"] - result["current_stock"]).round()
    return result.reset_index(drop=True)


def apply_whatif(metrics: pd.DataFrame, demand_increase_pct: float, new_lead_time: float,
                 service_level_z: float = 1.65) -> pd.DataFrame:
    df = metrics.copy()
    factor = 1 + demand_increase_pct / 100
    df["avg_daily_demand"] = (df["avg_daily_demand"] * factor).round(1)
    df["demand_std"] = (df["demand_std"] * factor).round(1)
    df["lead_time_days"] = new_lead_time
    df["safety_stock"] = (service_level_z * df["demand_std"] * np.sqrt(new_lead_time)).round()
    df["reorder_point"] = (df["avg_daily_demand"] * new_lead_time + df["safety_stock"]).round()
    df["status"] = df.apply(
        lambda r: "🔴 Reorder Required" if r.current_stock <= r.reorder_point else "🟢 Sufficient",
        axis=1,
    )
    df["stock_gap"] = (df["reorder_point"] - df["current_stock"]).round()
    return df
