"""Train and compare three regression models for Retail Intelligence.
Run: py -3.13 train_model.py
"""
from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

BASE = Path(__file__).resolve().parent
DATA_PATH = BASE / "retail_sales.csv"
MODEL_PATH = BASE / "retail_sales_model.pkl"
METRICS_PATH = BASE / "model_comparison.csv"
INFO_PATH = BASE / "best_model_info.json"
FEATURES = ["Store", "Product_Category", "Unit_Price", "Promotion", "Holiday_Season", "Weekend", "Month", "DayOfWeek"]
CATEGORICAL = ["Store", "Product_Category"]
NUMERIC = [c for c in FEATURES if c not in CATEGORICAL]


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    required = ["Date", "Store", "Product_Category", "Unit_Price", "Promotion", "Units_Sold", "Sales"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")
    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    for col in ["Unit_Price", "Promotion", "Units_Sold", "Sales"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=required).drop_duplicates().copy()
    df = df[(df["Unit_Price"] > 0) & (df["Units_Sold"] >= 0) & (df["Sales"] >= 0)]
    df["Holiday_Season"] = df["Date"].dt.month.isin([10, 11, 12]).astype(int)
    df["Weekend"] = (df["Date"].dt.dayofweek >= 5).astype(int)
    df["Month"] = df["Date"].dt.month
    df["DayOfWeek"] = df["Date"].dt.dayofweek
    if len(df) < 30:
        raise ValueError("At least 30 valid rows are required to train and evaluate the models.")
    return df


def make_pipeline(regressor):
    prep = ColumnTransformer([
        ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("numeric", StandardScaler(), NUMERIC),
    ])
    return Pipeline([("preprocessor", prep), ("regressor", regressor)])


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError("retail_sales.csv must be in the same folder as train_model.py")
    raw = pd.read_csv(DATA_PATH)
    df = clean_dataset(raw)
    X, y = df[FEATURES], df["Sales"]
    # Keep the same reproducible random split for a fair model comparison.
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42)
    candidates = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=200, min_samples_leaf=2, random_state=42, n_jobs=-1),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=150, learning_rate=0.05, max_depth=2, random_state=42),
    }
    rows, fitted = [], {}
    for name, estimator in candidates.items():
        pipe = make_pipeline(estimator)
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_test)
        rows.append({"Model": name, "MAE": mean_absolute_error(y_test, pred),
                     "RMSE": mean_squared_error(y_test, pred) ** 0.5, "R2": r2_score(y_test, pred)})
        fitted[name] = pipe
        print(f"{name}: MAE={rows[-1]['MAE']:.2f}, RMSE={rows[-1]['RMSE']:.2f}, R2={rows[-1]['R2']:.3f}")
    comparison = pd.DataFrame(rows).sort_values("MAE").reset_index(drop=True)
    best_name = str(comparison.iloc[0]["Model"])
    joblib.dump(fitted[best_name], MODEL_PATH)
    comparison.to_csv(METRICS_PATH, index=False)
    INFO_PATH.write_text(json.dumps({"best_model": best_name, "selection_metric": "MAE",
                                     "train_rows": len(X_train), "test_rows": len(X_test)}, indent=2), encoding="utf-8")
    print(f"\nBest model by lowest MAE: {best_name}")
    print(f"Saved selected model: {MODEL_PATH.name}")
    print(f"Saved comparison: {METRICS_PATH.name}")

if __name__ == "__main__":
    main()
