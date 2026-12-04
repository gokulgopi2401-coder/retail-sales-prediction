"""Daily sales forecasting using lag features and a chronological holdout."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


def daily_sales_series(df: pd.DataFrame) -> pd.Series:
    work = df.copy()
    work["Date"] = pd.to_datetime(work["Date"], errors="coerce")
    work["Sales"] = pd.to_numeric(work["Sales"], errors="coerce")
    work = work.dropna(subset=["Date", "Sales"])
    if work.empty:
        raise ValueError("No valid dated sales records are available.")
    series = work.groupby(work["Date"].dt.floor("D"))["Sales"].sum().sort_index()
    # Missing dates are retained as zero sales for a continuous calendar series.
    return series.asfreq("D", fill_value=0.0)


def _features(series: pd.Series) -> pd.DataFrame:
    frame = pd.DataFrame({"Sales": series})
    frame["lag_1"] = frame["Sales"].shift(1)
    frame["lag_7"] = frame["Sales"].shift(7)
    frame["rolling_7"] = frame["Sales"].shift(1).rolling(7).mean()
    frame["day_of_week"] = frame.index.dayofweek
    frame["month"] = frame.index.month
    return frame.dropna()


def forecast_sales(df: pd.DataFrame, horizon: int = 7):
    if horizon not in (7, 30):
        raise ValueError("Forecast horizon must be 7 or 30 days.")
    series = daily_sales_series(df)
    if len(series) < 45:
        raise ValueError(f"Only {len(series)} calendar days are available. At least 45 days are needed for this demo forecast.")
    training = _features(series)
    if len(training) < 25:
        raise ValueError("Not enough lag-feature rows to train the forecasting model.")
    # Chronological validation: last 20% of feature rows are held out.
    split = max(20, int(len(training) * 0.8))
    train, test = training.iloc[:split], training.iloc[split:]
    if test.empty:
        raise ValueError("Not enough rows for chronological validation.")
    validation_model = RandomForestRegressor(n_estimators=150, min_samples_leaf=2, random_state=42)
    validation_model.fit(train.drop(columns="Sales"), train["Sales"])
    test_pred = validation_model.predict(test.drop(columns="Sales"))
    metrics = {"MAE": float(mean_absolute_error(test["Sales"], test_pred)),
               "RMSE": float(mean_squared_error(test["Sales"], test_pred) ** 0.5),
               "Validation days": int(len(test))}
    final_model = RandomForestRegressor(n_estimators=150, min_samples_leaf=2, random_state=42)
    final_model.fit(training.drop(columns="Sales"), training["Sales"])
    history = list(series.astype(float).values)
    future_dates, future_values = [], []
    next_date = series.index[-1] + pd.Timedelta(days=1)
    for step in range(horizon):
        day = next_date + pd.Timedelta(days=step)
        lag1 = history[-1]
        lag7 = history[-7]
        rolling = float(np.mean(history[-7:]))
        row = pd.DataFrame([{"lag_1": lag1, "lag_7": lag7, "rolling_7": rolling,
                             "day_of_week": day.dayofweek, "month": day.month}])
        value = max(0.0, float(final_model.predict(row)[0]))
        history.append(value)
        future_dates.append(day)
        future_values.append(value)
    result = pd.DataFrame({"Date": future_dates, "Forecast_Sales": future_values})
    return result, metrics, series
