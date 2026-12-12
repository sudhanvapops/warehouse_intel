from html import escape

import streamlit as st
import plotly.express as px


SEG_COLORS = {"Fast Moving": "#51cf66", "Medium Moving": "#ffd43b", "Slow Moving": "#ff6b6b"}
SEG_ICONS  = {"Fast Moving": "🚀", "Medium Moving": "📦", "Slow Moving": "🐢"}


def render(df, segments):
    st.markdown("# 🔵 Product Segmentation")
    if segments.empty:
        st.info("Map a product column with at least two products to compare demand patterns.")
        return

    st.markdown(f"K-Means groups products into {segments['segment'].nunique()} demand segments.")
    st.markdown("---")

    # ── Summary cards ──────────────────────────────────────────────────────────
    cols = st.columns(3)
    for i, seg in enumerate(["Fast Moving", "Medium Moving", "Slow Moving"]):
        subset = segments[segments["segment"] == seg]
        prods = ", ".join(escape(str(product)) for product in subset["product_id"].head(5)) or "—"
        if len(subset) > 5:
            prods += f" · +{len(subset) - 5:,} more"
        cols[i].markdown(f"""
<div class="metric-card">
<h3>{SEG_ICONS.get(seg,'')}</h3>
<p><b style="font-size:1.1rem">{seg}</b></p>
<p style="color:#c0c8d8">{prods}</p>
</div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Scatter plot ───────────────────────────────────────────────────────────
    chart_rows = segments.sort_values("total_demand", ascending=False).groupby("segment", sort=False).head(20)
    if len(chart_rows) < len(segments):
        st.caption("Charts show up to 20 products per segment. The table includes every product.")
    optional = [col for col in ("avg_price", "promotion_rate") if col in segments]
    fig_scatter = px.scatter(
        chart_rows,
        x="avg_demand", y="total_demand",
        size="demand_std", color="segment",
        hover_data=["product_id", *optional],
        text="product_id",
        title="Product Segments: Avg Demand vs Total Demand (bubble = variability)",
        color_discrete_map=SEG_COLORS,
        template="plotly_dark",
    )
    fig_scatter.update_traces(textposition="top center")
    fig_scatter.update_layout(paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    st.plotly_chart(fig_scatter, use_container_width=True)

    # ── Bar comparison ─────────────────────────────────────────────────────────
    col_a, col_b = st.columns(2)

    fig_bar = px.bar(
        chart_rows.sort_values("total_demand", ascending=False),
        x="product_id", y="total_demand", color="segment",
        title="Total Demand by Product & Segment",
        color_discrete_map=SEG_COLORS,
        template="plotly_dark",
    )
    fig_bar.update_layout(showlegend=True, paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    col_a.plotly_chart(fig_bar, use_container_width=True)

    fig_std = px.bar(
        chart_rows.sort_values("demand_std", ascending=False),
        x="product_id", y="demand_std", color="segment",
        title="Demand Variability (Std Dev) by Product",
        color_discrete_map=SEG_COLORS,
        template="plotly_dark",
    )
    fig_std.update_layout(showlegend=False, paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    col_b.plotly_chart(fig_std, use_container_width=True)

    # ── Interpretation ─────────────────────────────────────────────────────────
    st.markdown("### 📌 Business Interpretation")
    interp = {
        "Fast Moving": "High demand velocity. Maintain high safety stock. Prioritize supplier relationships. Consider auto-replenishment.",
        "Medium Moving": "Moderate demand. Standard replenishment cycle. Monitor for seasonal shifts.",
        "Slow Moving": "Low demand velocity. Risk of overstock. Consider promotions or bundling to accelerate sell-through.",
    }
    for seg, text in interp.items():
        if segments["segment"].eq(seg).any():
            st.markdown(f"**{SEG_ICONS[seg]} {seg}:** {text}")

    st.markdown("---")
    st.dataframe(segments[["product_id", "segment", "total_demand", "avg_demand", "demand_std", *optional]].round(2),
                 use_container_width=True, hide_index=True)
