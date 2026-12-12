import os
import sys
from functools import cached_property

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(__file__))

from views import (
    anomalies,
    assistant,
    dashboard,
    dataset_upload,
    forecasting,
    inventory,
    report,
    segmentation,
    simulator,
)
from src.data_loader import get_summary_stats
from src.inventory_optimizer import compute_inventory_metrics
from src.forecasting import FORECAST_PERIODS, PERIOD_NAMES, forecast_future, train_and_evaluate
from src.clustering import segment_products
from src.anomaly_detection import detect_anomalies

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Smart Warehouse Intelligence",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stSidebar"] { background: #0f1117; }
[data-testid="stSidebar"] * { color: #e0e0e0 !important; }
.metric-card {
    background: linear-gradient(135deg, #1a1f2e, #252b3b);
    border: 1px solid #2d3548;
    border-radius: 12px;
    padding: 18px 22px;
    text-align: center;
}
.metric-card h3 { font-size: 2rem; margin: 0; color: #4f9dff; }
.metric-card p  { font-size: 0.85rem; margin: 0; color: #8892a4; letter-spacing: .5px; }
.section-header {
    font-size: 1.3rem; font-weight: 700;
    color: #4f9dff; margin: 16px 0 8px;
    border-bottom: 2px solid #2d3548; padding-bottom: 4px;
}
.alert-card {
    border-left: 4px solid #ff4b4b;
    background: #1e1212; border-radius: 6px;
    padding: 12px 16px; margin: 6px 0;
}
.stTabs [data-baseweb="tab"] { font-size: .95rem; }
</style>
""", unsafe_allow_html=True)


class WarehouseAnalysis:
    def __init__(self, df, frequency, is_demo):
        self.df = df
        self.frequency = frequency
        self.is_demo = is_demo

    @cached_property
    def stats(self):
        return get_summary_stats(self.df)

    @cached_property
    def inventory(self):
        return compute_inventory_metrics(self.df, frequency=self.frequency, simulated=self.is_demo)

    @cached_property
    def anomalies(self):
        return detect_anomalies(self.df)

    @cached_property
    def segments(self):
        return segment_products(self.df)

    @cached_property
    def forecast(self):
        with st.spinner("Training forecast models…"):
            results, models, best_model, features = train_and_evaluate(self.df)
            future = forecast_future(
                models, best_model, self.df, features,
                days_ahead=FORECAST_PERIODS[self.frequency], frequency=self.frequency,
            )
        return results, best_model, future


def render_dashboard():
    dashboard.render(df, analysis.stats, analysis.anomalies, frequency=frequency)


def render_inventory():
    inventory.render(df, analysis.inventory, simulated=is_demo, frequency=frequency)


def render_forecasting():
    forecasting.render(df, *analysis.forecast, frequency=frequency)


def render_segmentation():
    segmentation.render(df, analysis.segments)


def render_anomalies():
    anomalies.render(analysis.anomalies)


def render_simulator():
    simulator.render(df, analysis.inventory)


def render_assistant():
    assistant.render(
        df, analysis.inventory, analysis.forecast[0], analysis.anomalies, analysis.segments,
        simulated=is_demo,
    )


def render_report():
    report.render(
        df, analysis.stats, analysis.inventory, analysis.forecast[0], analysis.anomalies, analysis.segments,
        frequency=frequency, dataset_name=dataset_name, simulated=is_demo,
    )


df, dataset_name, frequency, dataset_id = dataset_upload.select_dataset()
is_demo = dataset_id == "demo"
if st.session_state.get("warehouse_dataset_id") != dataset_id:
    st.session_state["warehouse_dataset_id"] = dataset_id
    st.session_state["warehouse_analysis"] = WarehouseAnalysis(df, frequency, is_demo)
    st.session_state.pop("chat_history", None)
    st.session_state.pop("pending_question", None)
analysis = st.session_state["warehouse_analysis"]

# ── Sidebar navigation ─────────────────────────────────────────────────────────
page = st.navigation({
    "🏭 Warehouse Intel": [
        st.Page(
            render_dashboard,
            title="Dashboard", icon="📊", default=True,
        ),
        st.Page(
            render_inventory,
            title="Inventory Optimization", icon="📦", url_path="inventory",
        ),
        st.Page(
            render_forecasting,
            title="Demand Forecasting", icon="📈", url_path="forecasting",
        ),
        st.Page(
            render_segmentation,
            title="Product Segmentation", icon="🔵", url_path="segmentation",
        ),
        st.Page(
            render_anomalies,
            title="Anomaly Detection", icon="🚨", url_path="anomalies",
        ),
        st.Page(
            render_simulator,
            title="What-If Simulator", icon="⚙️", url_path="simulator",
        ),
        st.Page(
            render_assistant,
            title="AI Assistant", icon="🤖", url_path="assistant",
        ),
        st.Page(
            render_report,
            title="Executive Report", icon="📋", url_path="report",
        ),
    ],
})

first_date, last_date = df["date"].min(), df["date"].max()
st.sidebar.text(f"Active dataset: {dataset_name}")
st.sidebar.caption(
    f"{len(df):,} records · {analysis.stats['total_products']:,} products · {analysis.stats['total_stores']:,} locations · "
    f"{first_date:%Y-%m-%d} to {last_date:%Y-%m-%d}"
)
if is_demo:
    st.sidebar.caption("Demo stock and lead times are simulated.")
else:
    missing_periods = len(pd.date_range(first_date, last_date, freq=frequency)) - df["date"].nunique()
    if missing_periods > 0:
        st.sidebar.caption(f"{missing_periods:,} {PERIOD_NAMES[frequency]} have no records. Gaps are kept as missing.")
page.run()
