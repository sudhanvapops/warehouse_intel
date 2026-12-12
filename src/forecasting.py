import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb


FORECAST_PERIODS = {"D": 30, "W-SUN": 4, "MS": 3}
PERIOD_NAMES = {"D": "days", "W-SUN": "weeks", "MS": "months"}
MIN_FORECAST_PERIODS = 5
FORECAST_COLUMNS = ["date", "store_id", "product_id", "predicted_demand"]


def add_calendar_features(data: pd.DataFrame) -> None:
    data["dayofyear"] = data["date"].dt.day_of_year
    data["month"] = data["date"].dt.month
    data["weekday"] = data["date"].dt.day_of_week
    data["quarter"] = data["date"].dt.quarter


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    add_calendar_features(data)
    data["store_enc"] = LabelEncoder().fit_transform(data["store_id"])
    data["product_enc"] = LabelEncoder().fit_transform(data["product_id"])
    return data


def train_and_evaluate(df: pd.DataFrame):
    dates = df["date"].drop_duplicates().sort_values()
    if len(dates) < MIN_FORECAST_PERIODS:
        return {}, {}, None, []

    data = build_features(df)
    feature_cols = ["dayofyear", "month", "weekday", "quarter",
                    "store_enc", "product_enc"]
    feature_cols.extend(
        col for col in ("price", "promotion") if col in data and data[col].notna().all()
    )
    X = data[feature_cols]
    y = data["demand"]

    test_periods = max(2, int(np.ceil(len(dates) * 0.2)))
    train = data["date"] < dates.iloc[-test_periods]
    X_train, X_test, y_train, y_test = X.loc[train], X.loc[~train], y.loc[train], y.loc[~train]

    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=100, max_depth=16, max_samples=min(len(X_train), 30_000),
            random_state=42, n_jobs=4,
        ),
        "XGBoost": xgb.XGBRegressor(n_estimators=100, random_state=42, n_jobs=4, verbosity=0),
    }

    results = {}
    trained = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        results[name] = {
            "RMSE": round(np.sqrt(mean_squared_error(y_test, preds)), 2),
            "MAE": round(mean_absolute_error(y_test, preds), 2),
            "R²": round(r2_score(y_test, preds), 4),
        }
        trained[name] = model

    best_model_name = min(results, key=lambda k: results[k]["RMSE"])
    trained[best_model_name].fit(X, y)
    return results, trained, best_model_name, feature_cols


def forecast_future(trained_models, best_model_name, df, feature_cols, days_ahead=30, *, frequency="D"):
    if best_model_name is None:
        return pd.DataFrame(columns=FORECAST_COLUMNS)

    data = build_features(df)
    offset = pd.tseries.frequencies.to_offset(frequency)
    future_dates = pd.date_range(data["date"].max() + offset, periods=days_ahead, freq=offset)
    latest = data.sort_values("date").drop_duplicates(["store_id", "product_id"], keep="last")
    columns = ["store_id", "product_id", "store_enc", "product_enc"]
    if "price" in feature_cols:
        columns.append("price")
    future_df = latest[columns].merge(pd.DataFrame({"date": future_dates}), how="cross")
    add_calendar_features(future_df)
    if "promotion" in feature_cols:
        future_df["promotion"] = 0
    model = trained_models[best_model_name]
    predictions = model.predict(future_df[feature_cols])
    future_df["predicted_demand"] = predictions.clip(0) if df["demand"].ge(0).all() else predictions
    return future_df[FORECAST_COLUMNS]
