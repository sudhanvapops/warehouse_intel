from html import escape

import streamlit as st
import plotly.graph_objects as go


def render(df, inv_metrics, *, simulated=True, frequency="D"):
    st.markdown("# 📦 Inventory Optimization Engine")
    if inv_metrics.empty:
        st.info("Map stock on hand and lead time in days to calculate safety stock and reorder points.")
        return

    if simulated:
        st.info("The demo uses simulated stock and lead times. Safety stock uses a 95% service level.")
    else:
        st.caption("Stock uses the latest snapshot per location. Reorder points use average lead time and a 95% service level.")
        if len(inv_metrics) < df["product_id"].nunique():
            st.info("Products with missing stock or lead-time values in their latest snapshots are excluded.")
        if frequency != "D":
            st.caption("Daily demand and variability are estimated from the selected reporting period.")
    st.markdown("---")

    # ── Status summary ─────────────────────────────────────────────────────────
    risky = inv_metrics[inv_metrics["status"].str.contains("Reorder")]
    ok = inv_metrics[~inv_metrics["status"].str.contains("Reorder")]

    c1, c2 = st.columns(2)
    c1.metric("🔴 Products Needing Reorder", len(risky))
    c2.metric("🟢 Products Sufficient", len(ok))

    st.markdown("---")
    st.markdown("### 📊 Product Risk Table")
    display_cols = ["product_id", "avg_daily_demand", "demand_std", "lead_time_days",
                    "current_stock", "safety_stock", "reorder_point", "stock_gap", "status"]
    # st.dataframe(
    #     inv_metrics[display_cols].style
    #         .applymap(lambda v: "background-color:#3d1515; color:#ff6b6b" if "Reorder" in str(v) else
    #                             "background-color:#0d2e1a; color:#51cf66" if "Sufficient" in str(v) else "",
    #                   subset=["status"]),
    #     use_container_width=True,
    #     height=200,
    # )

    st.dataframe(
        inv_metrics[display_cols].style
            .map(
                lambda v: "background-color:#3d1515; color:#ff6b6b" if "Reorder" in str(v) else
                        "background-color:#0d2e1a; color:#51cf66" if "Sufficient" in str(v) else "",
                subset=["status"]
            ),
        use_container_width=True,
        height=200,
    )
        # ── Reorder bar chart ──────────────────────────────────────────────────────
    st.markdown("### 📈 Stock vs Reorder Point")
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Current Stock",
        x=inv_metrics["product_id"],
        y=inv_metrics["current_stock"],
        marker_color="#4f9dff",
    ))
    fig.add_trace(go.Bar(
        name="Reorder Point",
        x=inv_metrics["product_id"],
        y=inv_metrics["reorder_point"],
        marker_color="#ff6b6b",
    ))
    fig.add_trace(go.Bar(
        name="Safety Stock",
        x=inv_metrics["product_id"],
        y=inv_metrics["safety_stock"],
        marker_color="#ffd43b",
    ))
    fig.update_layout(
        barmode="group", template="plotly_dark",
        paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
        legend=dict(orientation="h", y=1.1),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Reorder alerts ─────────────────────────────────────────────────────────
    if not risky.empty:
        st.markdown("### 🔴 Reorder Recommendations")
        for _, row in risky.nlargest(20, "stock_gap").iterrows():
            st.markdown(f"""
<div class="alert-card">
<b>⚠️ {escape(str(row.product_id))}</b> — Current Stock: <b>{row.current_stock:.0f}</b> |
Reorder Point: <b>{row.reorder_point:.0f}</b> | 
Shortfall: <b>{max(row.stock_gap, 0):.0f} units</b><br>
Suggest ordering at least <b>{int(row.safety_stock + row.avg_daily_demand * row.lead_time_days):.0f} units</b> to cover lead time + safety stock.
</div>""", unsafe_allow_html=True)
    else:
        st.success("✅ All products are above their reorder points. No immediate action required.")
