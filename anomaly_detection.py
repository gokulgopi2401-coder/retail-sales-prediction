"""Detect unusual daily sales totals using Isolation Forest."""
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(df: pd.DataFrame, contamination: float = 0.05) -> pd.DataFrame:
    work = df.copy()
    work["Date"] = pd.to_datetime(work["Date"], errors="coerce")
    work["Sales"] = pd.to_numeric(work["Sales"], errors="coerce")
    work = work.dropna(subset=["Date", "Sales"])
    daily = work.groupby(work["Date"].dt.floor("D"))["Sales"].sum().sort_index().rename("Daily_Sales").to_frame()
    if len(daily) < 14:
        raise ValueError(f"Only {len(daily)} distinct sales days are available. At least 14 are needed for anomaly detection.")
    daily["DayOfWeek"] = daily.index.dayofweek
    daily["Month"] = daily.index.month
    model = IsolationForest(n_estimators=150, contamination=contamination, random_state=42)
    daily["Anomaly_Flag"] = model.fit_predict(daily[["Daily_Sales", "DayOfWeek", "Month"]])
    daily["Status"] = daily["Anomaly_Flag"].map({1: "Normal", -1: "Unusual"})
    daily["Anomaly_Score"] = model.decision_function(daily[["Daily_Sales", "DayOfWeek", "Month"]])
    return daily.reset_index(names="Date").sort_values("Date")
