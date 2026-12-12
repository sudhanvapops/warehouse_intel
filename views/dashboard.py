from html import escape

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from src.forecasting import PERIOD_NAMES


COLORS = ["#4f9dff", "#ff6b6b", "#51cf66", "#ffd43b", "#cc5de8"]


def metric_card(col, label, value):
    col.markdown(f"""
    <div class="metric-card">
        <h3>{escape(str(value))}</h3>
        <p>{label}</p>
    </div>""", unsafe_allow_html=True)


def render(df, stats, anomaly_df, *, frequency="D"):
    st.markdown("# 📊 Inventory Analytics Dashboard")
    st.markdown("---")

    # ── KPI Row ────────────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    metric_card(c1, "Total Demand", f"{stats['total_demand']:,}")
    metric_card(c2, "Products", stats['total_products'])
    metric_card(c3, "Locations", stats['total_stores'])
    metric_card(c4, f"Avg. Demand per {PERIOD_NAMES[frequency][:-1].title()}", stats['avg_demand'])
    metric_card(c5, "🏆 Top Product", stats['top_product'])
    metric_card(c6, "🏪 Top Location", stats['top_store'])

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Demand Trend ──────────────────────────────────────────────────────────
    demand_by_date = df.groupby("date")["demand"].sum().reset_index()
    fig_trend = px.area(
        demand_by_date, x="date", y="demand",
        title="📈 Total Demand Over Time",
        color_discrete_sequence=["#4f9dff"],
        template="plotly_dark",
    )
    fig_trend.update_layout(showlegend=False, paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    st.plotly_chart(fig_trend, use_container_width=True)

    col_a, col_b = st.columns(2)

    # ── Demand by Product ─────────────────────────────────────────────────────
    by_prod = df.groupby("product_id")["demand"].sum().reset_index().sort_values("demand", ascending=False)
    top_products = by_prod.head(20)
    fig_prod = px.bar(
        top_products, x="product_id", y="demand",
        title="📦 Demand by Product" if len(by_prod) <= 20 else "📦 Demand by Top 20 Products",
        color="product_id", color_discrete_sequence=COLORS,
        template="plotly_dark",
    )
    fig_prod.update_layout(showlegend=False, paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    col_a.plotly_chart(fig_prod, use_container_width=True)

    # ── Demand by Store ───────────────────────────────────────────────────────
    by_store = df.groupby("store_id")["demand"].sum().reset_index().sort_values("demand", ascending=False)
    fig_store = px.bar(
        by_store.head(20), x="store_id", y="demand",
        title="🏪 Demand by Location" if len(by_store) <= 20 else "🏪 Demand by Top 20 Locations",
        color="store_id", color_discrete_sequence=COLORS[1:],
        template="plotly_dark",
    )
    fig_store.update_layout(showlegend=False, paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    col_b.plotly_chart(fig_store, use_container_width=True)

    # ── Promotion Impact ──────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🎯 Promotion Impact Analysis</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)

    chart_data = df[df["product_id"].isin(top_products["product_id"])]
    if "promotion" in chart_data and chart_data["promotion"].nunique() == 2:
        promo_avg = chart_data.groupby(["product_id", "promotion"])["demand"].mean().reset_index()
        promo_avg["promotion"] = promo_avg["promotion"].map({0: "No Promo", 1: "With Promo"})
        fig_promo = px.bar(
            promo_avg, x="product_id", y="demand", color="promotion",
            barmode="group", title="Average Demand by Promotion Status",
            color_discrete_map={"No Promo": "#4f9dff", "With Promo": "#ff6b6b"},
            template="plotly_dark",
        )
        fig_promo.update_layout(paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
        c1.plotly_chart(fig_promo, use_container_width=True)
    else:
        c1.info("Promotion comparison needs records both with and without promotions.")

    # Monthly heatmap
    df2 = chart_data[["date", "product_id", "demand"]].copy()
    df2["month"] = df2["date"].dt.strftime("%b")
    month_prod = df2.groupby(["month", "product_id"])["demand"].mean().reset_index()
    pivot = month_prod.pivot(index="product_id", columns="month", values="demand")
    month_order = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    pivot = pivot.reindex(columns=[m for m in month_order if m in pivot.columns])

    fig_heat = go.Figure(data=go.Heatmap(
        z=pivot.values, x=pivot.columns.tolist(), y=pivot.index.tolist(),
        colorscale="Blues",
    ))
    fig_heat.update_layout(
        title="Monthly Avg Demand Heatmap by Product",
        template="plotly_dark",
        paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
    )
    c2.plotly_chart(fig_heat, use_container_width=True)

    # ── Anomaly highlight on trend ────────────────────────────────────────────
    st.markdown('<div class="section-header">🚨 Anomaly Overview</div>', unsafe_allow_html=True)
    if len(df) < 5:
        st.info("Anomaly detection needs at least five records.")
    else:
        anom_count = anomaly_df["is_anomaly"].sum()
        st.info(f"**{anom_count:,} anomalies** detected with Isolation Forest. Open Anomaly Detection for details.")
