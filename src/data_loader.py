from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "inventory_demand_forecasting_dataset.csv"

@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # --- Simulated columns (documented assumptions) ---
    np.random.seed(42)
    products = df["product_id"].unique()

    # Current stock: random between 20 and 200 per product-store combo
    stock_map = {
        (row.store_id, row.product_id): np.random.randint(20, 200)
        for _, row in df.drop_duplicates(["store_id", "product_id"]).iterrows()
    }
    df["current_stock"] = df.apply(lambda r: stock_map[(r.store_id, r.product_id)], axis=1)

    # Supplier lead time: 3–14 days per product
    lead_map = {p: np.random.randint(3, 15) for p in products}
    df["lead_time_days"] = df["product_id"].map(lead_map)

    return df


def get_summary_stats(df):
    return {
        "total_demand": round(df["demand"].sum(), 2),
        "total_products": df["product_id"].nunique(),
        "total_stores": df["store_id"].nunique(),
        "avg_demand": round(df.groupby("date")["demand"].sum().mean(), 1),
        "top_product": df.groupby("product_id")["demand"].sum().idxmax(),
        "top_store": df.groupby("store_id")["demand"].sum().idxmax(),
    }
