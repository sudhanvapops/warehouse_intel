import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def segment_products(df: pd.DataFrame) -> pd.DataFrame:
    product_periods = df.groupby(["product_id", "date"], as_index=False)["demand"].sum()
    grp = product_periods.groupby("product_id").agg(
        total_demand=("demand", "sum"),
        avg_demand=("demand", "mean"),
        demand_std=("demand", "std"),
    ).reset_index()
    if len(grp) < 2:
        return pd.DataFrame()

    grp["demand_std"] = grp["demand_std"].fillna(0)
    for source, target in (("price", "avg_price"), ("promotion", "promotion_rate")):
        if source in df:
            grp[target] = grp["product_id"].map(df.groupby("product_id")[source].mean())

    features = ["total_demand", "avg_demand", "demand_std"]
    scaler = StandardScaler()
    X = scaler.fit_transform(grp[features])

    n_clusters = min(3, len(grp[features].drop_duplicates()))
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    grp["cluster"] = kmeans.fit_predict(X)

    # Label clusters by average total demand
    cluster_demand = grp.groupby("cluster")["total_demand"].mean()
    order = cluster_demand.sort_values(ascending=False).index.tolist()
    labels = {1: ["Medium Moving"], 2: ["Fast Moving", "Slow Moving"],
              3: ["Fast Moving", "Medium Moving", "Slow Moving"]}
    label_map = dict(zip(order, labels[len(order)]))
    grp["segment"] = grp["cluster"].map(label_map)

    return grp
