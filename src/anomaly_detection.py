import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(df: pd.DataFrame, contamination: float = 0.05) -> pd.DataFrame:
    data = df.copy()
    data["is_anomaly"] = False
    data["anomaly_type"] = "Normal"
    if len(data) < 5:
        return data

    features = ["demand"] + [
        col for col in ("price", "promotion") if col in data and data[col].notna().all()
    ]
    X = data[features]

    iso = IsolationForest(contamination=contamination, random_state=42, n_estimators=100)
    data["anomaly_score"] = iso.fit_predict(X)
    data["is_anomaly"] = data["anomaly_score"] == -1

    # Classify anomaly type
    median_demand = data["demand"].median()
    threshold = abs(median_demand) * 0.5
    data.loc[data["is_anomaly"] & (data["demand"] > median_demand + threshold), "anomaly_type"] = "Demand Spike"
    data.loc[data["is_anomaly"] & (data["demand"] < median_demand - threshold), "anomaly_type"] = "Demand Drop"
    data.loc[data["is_anomaly"] & (data["anomaly_type"] == "Normal"), "anomaly_type"] = "Abnormal Pattern"

    return data
