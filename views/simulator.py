from html import escape

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from src.inventory_optimizer import apply_whatif


def render(df, inv_metrics):
    st.markdown("# ⚙️ What-If Simulator")
    if inv_metrics.empty:
        st.info("Map stock on hand and lead time in days to simulate changes to reorder points.")
        return

    st.markdown("Adjust business parameters and instantly see the impact on safety stock and reorder points.")
    st.markdown("---")

    col_ctrl, col_result = st.columns([1, 2])

    with col_ctrl:
        st.markdown("### 🎛️ Simulation Controls")
        demand_increase = st.slider("📈 Demand Increase (%)", min_value=0, max_value=100, value=0, step=5,
                                    help="Simulate % increase in average daily demand")
        current_lead_time = max(0, round(inv_metrics["lead_time_days"].mean()))
        new_lead_time = st.slider("🚚 Supplier Lead Time (days)", min_value=0, max_value=max(30, current_lead_time),
                                   value=current_lead_time,
                                   help="Adjust expected delivery lead time")
        service_level = st.selectbox("🎯 Service Level", ["90% (Z=1.28)", "95% (Z=1.65)", "99% (Z=2.33)"],
                                      index=1)
        z_map = {"90% (Z=1.28)": 1.28, "95% (Z=1.65)": 1.65, "99% (Z=2.33)": 2.33}
        z_val = z_map[service_level]

        st.markdown("---")
        st.markdown("**Simulation Summary**")
        st.write(f"Demand Factor: **+{demand_increase}%**")
        st.write(f"Lead Time: **{new_lead_time} days**")
        st.write(f"Service Level Z: **{z_val}**")

    simulated = apply_whatif(inv_metrics.copy(), demand_increase, new_lead_time, z_val)

    with col_result:
        st.markdown("### 📊 Impact on Inventory Metrics")
        tabs = st.tabs(["📋 Comparison Table", "📈 Visual Comparison"])

        with tabs[0]:
            compare = inv_metrics[["product_id","safety_stock","reorder_point","status"]].copy()
            compare.columns = ["product_id","Safety Stock (Before)","ROP (Before)","Status (Before)"]
            sim_cols = simulated[["product_id","safety_stock","reorder_point","status"]].copy()
            sim_cols.columns = ["product_id","Safety Stock (After)","ROP (After)","Status (After)"]
            merged = compare.merge(sim_cols, on="product_id")
            merged["SS Change"] = (merged["Safety Stock (After)"] - merged["Safety Stock (Before)"]).apply(
                lambda x: f"▲ +{x:.0f}" if x > 0 else f"▼ {x:.0f}" if x < 0 else "—"
            )
            merged["ROP Change"] = (merged["ROP (After)"] - merged["ROP (Before)"]).apply(
                lambda x: f"▲ +{x:.0f}" if x > 0 else f"▼ {x:.0f}" if x < 0 else "—"
            )
            st.dataframe(merged, use_container_width=True, hide_index=True)

        with tabs[1]:
            fig = go.Figure()
            bar_width = 0.25
            products = inv_metrics["product_id"].tolist()
            x_idx = list(range(len(products)))

            fig.add_trace(go.Bar(name="ROP Before", x=products, y=inv_metrics["reorder_point"], marker_color="#4f9dff"))
            fig.add_trace(go.Bar(name="ROP After", x=products, y=simulated["reorder_point"], marker_color="#ff6b6b"))
            fig.add_trace(go.Bar(name="Safety Stock Before", x=products, y=inv_metrics["safety_stock"], marker_color="#51cf66"))
            fig.add_trace(go.Bar(name="Safety Stock After", x=products, y=simulated["safety_stock"], marker_color="#ffd43b"))

            fig.update_layout(
                barmode="group",
                title="Before vs After: Reorder Point & Safety Stock",
                template="plotly_dark",
                paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
                legend=dict(orientation="h", y=1.1),
            )
            st.plotly_chart(fig, use_container_width=True)

    # ── Alerts ────────────────────────────────────────────────────────────────
    st.markdown("### 🔔 Status After Simulation")
    for _, row in simulated.nlargest(20, "stock_gap").iterrows():
        color = "#ff4b4b" if "Reorder" in row.status else "#51cf66"
        st.markdown(f"""
<div style="border-left:4px solid {color}; background:#1a1a2e; border-radius:6px; padding:10px 14px; margin:4px 0">
<b>{escape(str(row.product_id))}</b> · Current Stock: {row.current_stock:.0f} · Simulated ROP: {row.reorder_point:.0f} · <b>{row.status}</b>
</div>""", unsafe_allow_html=True)
