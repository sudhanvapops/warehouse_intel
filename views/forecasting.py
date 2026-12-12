import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from src.forecasting import FORECAST_PERIODS, MIN_FORECAST_PERIODS, PERIOD_NAMES


def render(df, forecast_results, best_model_name, future_df, *, frequency="D"):
    st.markdown("# 📈 Demand Forecasting")
    if not forecast_results:
        st.info(f"Forecasting needs at least {MIN_FORECAST_PERIODS} distinct reporting periods in the selected dataset.")
        return

    st.markdown("The model with the lowest error on the most recent historical periods supplies the forecast.")
    if all(col in df and df[col].notna().all() for col in ("price", "promotion")):
        st.caption("The forecast holds the last recorded price and assumes no future promotions.")
    elif "price" in df and df["price"].notna().all():
        st.caption("The forecast holds the last recorded price.")
    elif "promotion" in df and df["promotion"].notna().all():
        st.caption("The forecast assumes no future promotions.")
    st.markdown("---")

    # ── Model comparison ───────────────────────────────────────────────────────
    st.markdown("### 🏆 Model Performance Comparison")
    results_df = pd.DataFrame(forecast_results).T.reset_index().rename(columns={"index": "Model"})
    results_df["Best"] = results_df["Model"].apply(lambda m: "⭐ Best" if m == best_model_name else "")

    c1, c2, c3 = st.columns([1.5, 1, 1])
    c1.markdown(f"**Best Model:** `{best_model_name}`")
    c2.metric("RMSE", forecast_results[best_model_name]["RMSE"])
    c3.metric("R² Score", forecast_results[best_model_name]["R²"])

    st.dataframe(
        results_df[["Model", "RMSE", "MAE", "R²", "Best"]],
        use_container_width=True, hide_index=True,
    )

    # ── Metric bar charts ──────────────────────────────────────────────────────
    col_a, col_b = st.columns(2)
    fig_rmse = px.bar(results_df, x="Model", y="RMSE", color="Model",
                      title="RMSE by Model (lower = better)",
                      color_discrete_sequence=["#4f9dff","#ff6b6b","#51cf66"],
                      template="plotly_dark")
    fig_rmse.update_layout(showlegend=False, paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    col_a.plotly_chart(fig_rmse, use_container_width=True)

    fig_r2 = px.bar(results_df, x="Model", y="R²", color="Model",
                    title="R² Score by Model (higher = better)",
                    color_discrete_sequence=["#4f9dff","#ff6b6b","#51cf66"],
                    template="plotly_dark")
    fig_r2.update_layout(showlegend=False, paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    col_b.plotly_chart(fig_r2, use_container_width=True)

    st.markdown(f"### 🔮 Forecast for the Next {FORECAST_PERIODS[frequency]} {PERIOD_NAMES[frequency].title()}")
    products = sorted(future_df["product_id"].unique())
    product_filter = None
    if len(products) > 1:
        product_filter = st.selectbox(
            "Filter by Product", [None, *products],
            format_func=lambda product: "All products" if product is None else product,
        )

    historical_data = df
    forecast_data = future_df
    if product_filter is not None:
        historical_data = df[df["product_id"] == product_filter]
        forecast_data = future_df[future_df["product_id"] == product_filter]

    hist = historical_data.groupby("date")["demand"].sum().reset_index()
    plot_future = forecast_data.groupby("date")["predicted_demand"].sum().reset_index()

    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(
        x=hist["date"], y=hist["demand"],
        name="Historical Demand", line=dict(color="#4f9dff", width=1.5),
    ))
    fig_fc.add_trace(go.Scatter(
        x=plot_future["date"], y=plot_future["predicted_demand"],
        name=f"Forecast ({best_model_name})",
        line=dict(color="#ff6b6b", width=2, dash="dash"),
    ))
    fig_fc.update_layout(
        title="Demand Forecast",
        template="plotly_dark",
        paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
        legend=dict(orientation="h", y=1.1),
    )
    st.plotly_chart(fig_fc, use_container_width=True)

    # ── Forecast table ─────────────────────────────────────────────────────────
    with st.expander("📄 View Forecast Data"):
        table = forecast_data[["date", "store_id", "product_id", "predicted_demand"]]
        st.dataframe(table.round({"predicted_demand": 1}), use_container_width=True)
