import re
from datetime import datetime

from src.forecasting import MIN_FORECAST_PERIODS, PERIOD_NAMES


def _label(value) -> str:
    return re.sub(r"([\\`*_\[\]<>|])", r"\\\1", " ".join(str(value).splitlines()))


def generate_report(df, stats, inv_metrics, forecast_results, anomaly_df, segments, *,
                    frequency="D", dataset_name="Built-in demo", simulated=True) -> str:
    first_date, last_date = df["date"].min(), df["date"].max()
    period = PERIOD_NAMES[frequency][:-1]
    recommendations = []
    lines = [
        "# Warehouse Intelligence Report", "",
        f"- **Dataset:** {_label(dataset_name)}",
        f"- **Generated:** {datetime.now():%Y-%m-%d %H:%M}",
        f"- **Observed period:** {first_date:%Y-%m-%d} to {last_date:%Y-%m-%d}", "",
        "## Demand trends", "",
        f"- Total recorded demand: {stats['total_demand']:,}",
        f"- Average demand per reported {period}: {stats['avg_demand']:,}",
        f"- Products tracked: {stats['total_products']:,}",
        f"- Locations tracked: {stats['total_stores']:,}",
        f"- Highest recorded product demand: {_label(stats['top_product'])}",
        f"- Highest recorded location demand: {_label(stats['top_store'])}",
    ]
    if "promotion" in df:
        promotion = df.groupby("promotion")["demand"].mean()
        if {0, 1} <= set(promotion.index):
            lines.append(f"- Average demand per record: {promotion[0]:,.2f} without promotion and {promotion[1]:,.2f} with promotion.")

    lines.extend(["", "## Inventory optimization", ""])
    if inv_metrics.empty:
        lines.append("Safety stock and reorder points require stock on hand and lead time in days.")
    else:
        if simulated:
            lines.append("Demo stock and lead times are simulated.")
        else:
            lines.append("Metrics use the latest stock snapshot per location and average lead time by product.")
        if len(inv_metrics) < stats["total_products"]:
            lines.append("Products with incomplete stock or lead-time snapshots are excluded.")
        reorder_count = inv_metrics["stock_gap"].ge(0).sum()
        if reorder_count:
            recommendations.append("Review replenishment for products at or below their reorder points.")
        lines.extend([
            "", f"**Products at or below their reorder point:** {reorder_count:,}", "",
            "| Product | Safety stock | Reorder point | Current stock | Status |",
            "|---|---:|---:|---:|---|",
        ])
        for row in inv_metrics.nlargest(20, "stock_gap").itertuples():
            lines.append(f"| {_label(row.product_id)} | {row.safety_stock:g} | {row.reorder_point:g} | {row.current_stock:g} | {row.status} |")
        if len(inv_metrics) > 20:
            lines.extend(["", "The table shows up to 20 products, ordered by stock shortfall."])

    lines.extend(["", "## Demand forecasting", ""])
    if forecast_results:
        best_model = min(forecast_results, key=lambda name: forecast_results[name]["RMSE"])
        recommendations.append(f"Use {best_model} as the starting point for reviewing the demand forecast.")
        lines.extend([
            f"**Selected model:** {best_model}", "",
            "Model errors use the most recent historical periods as the test set.", "",
            "| Model | RMSE | MAE | R² |", "|---|---:|---:|---:|",
        ])
        for model, metrics in forecast_results.items():
            lines.append(f"| {model} | {metrics['RMSE']} | {metrics['MAE']} | {metrics['R²']} |")
    else:
        lines.append(f"Forecasting requires at least {MIN_FORECAST_PERIODS} distinct reporting periods.")

    lines.extend(["", "## Product segmentation", ""])
    if segments.empty:
        lines.append("Segmentation requires at least two distinct products.")
    else:
        for name, product_count in segments["segment"].value_counts().items():
            lines.append(f"- **{name}:** {product_count:,} products")

    lines.extend(["", "## Anomaly detection", ""])
    if len(anomaly_df) < 5:
        lines.append("Anomaly detection requires at least five records.")
    else:
        flagged = anomaly_df["is_anomaly"].sum()
        lines.append(f"**Flagged records:** {flagged:,}")
        if flagged:
            recommendations.append(f"Review the {flagged:,} flagged records for data errors or unusual demand.")
        for kind, count in anomaly_df.loc[anomaly_df["is_anomaly"], "anomaly_type"].value_counts().items():
            lines.append(f"- {kind}: {count:,}")

    if recommendations:
        lines.extend(["", "## Recommendations", ""])
        lines.extend(f"- {recommendation}" for recommendation in recommendations)

    return "\n".join(lines) + "\n"
