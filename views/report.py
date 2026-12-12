import streamlit as st

from src.report_generator import generate_report


def render(df, stats, inv_metrics, forecast_results, anomaly_df, segments, *,
           frequency="D", dataset_name="Built-in demo", simulated=True):
    st.markdown("# 📋 Automated Executive Report")
    st.markdown("Auto-generated summary of all intelligence findings. Download as Markdown.")
    st.markdown("---")

    report_md = generate_report(
        df, stats, inv_metrics, forecast_results, anomaly_df, segments,
        frequency=frequency, dataset_name=dataset_name, simulated=simulated,
    )

    col_a, col_b = st.columns([3, 1])
    col_a.markdown("### Report Preview")
    col_b.download_button(
        label="⬇️ Download Report (.md)",
        data=report_md,
        file_name="warehouse_executive_report.md",
        mime="text/markdown",
        use_container_width=True,
    )

    # Also offer plain text
    plain = report_md.replace("#", "").replace("**", "").replace("*", "").replace("|", " | ")
    col_b.download_button(
        label="⬇️ Download Report (.txt)",
        data=plain,
        file_name="warehouse_executive_report.txt",
        mime="text/plain",
        use_container_width=True,
    )

    st.markdown("---")
    st.markdown(report_md)
