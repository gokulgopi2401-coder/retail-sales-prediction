"""Shared data, model and reporting functions for Retail Intelligence."""
from pathlib import Path
import json
import joblib
import pandas as pd
import streamlit as st
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "retail_sales_model.pkl"
DATA_PATH = BASE_DIR / "retail_sales.csv"
COMPARISON_PATH = BASE_DIR / "model_comparison.csv"
INFO_PATH = BASE_DIR / "best_model_info.json"
HOLIDAY_MONTHS = {10, 11, 12}
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DATA_COLUMNS = ["Date", "Store", "Product_Category", "Unit_Price", "Promotion", "Holiday_Season", "Weekend", "Units_Sold", "Sales"]
FEATURES = ["Store", "Product_Category", "Unit_Price", "Promotion", "Holiday_Season", "Weekend", "Month", "DayOfWeek"]


def load_data():
    df = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    df["Month"] = df["Date"].dt.month
    df["DayOfWeek"] = df["Date"].dt.dayofweek
    return df


def check_data(df):
    return [c for c in DATA_COLUMNS if c not in df.columns]


def check_model(model):
    expected = getattr(model, "feature_names_in_", None)
    if expected is None:
        return []
    return [f"Model expects unsupported feature columns: {list(expected)}"] if list(expected) != FEATURES else []


def options(df, column):
    return sorted(df[column].dropna().unique().tolist())


def price_range(df, category):
    prices = df.loc[df["Product_Category"] == category, "Unit_Price"]
    return float(prices.min()), float(prices.max())


def build_row(store, category, unit_price, promotion, chosen_date):
    return pd.DataFrame([{"Store": store, "Product_Category": category, "Unit_Price": float(unit_price),
        "Promotion": int(promotion), "Holiday_Season": int(chosen_date.month in HOLIDAY_MONTHS),
        "Weekend": int(chosen_date.weekday() >= 5), "Month": chosen_date.month,
        "DayOfWeek": chosen_date.weekday()}])[FEATURES]


def evaluate_model(model, df):
    X, y = df[FEATURES], df["Sales"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42)
    pred = model.predict(X_test)
    metrics = {"R2": float(r2_score(y_test, pred)), "MAE": float(mean_absolute_error(y_test, pred)),
               "RMSE": float(mean_squared_error(y_test, pred) ** 0.5),
               "Test records": int(len(y_test)), "Training records": int(len(y_train))}
    frame = df.loc[X_test.index, ["Date", "Store", "Product_Category", "Promotion"]].copy()
    frame["Actual"], frame["Predicted"] = y_test.values, pred
    frame["Error"] = frame["Predicted"] - frame["Actual"]
    return metrics, frame


def feature_importance(model):
    try:
        names = model.named_steps["preprocessor"].get_feature_names_out()
        reg = model.named_steps["regressor"]
        scores = getattr(reg, "feature_importances_", None)
        if scores is None:
            return pd.DataFrame(columns=["Feature", "Importance"])
        totals = {}
        for name, score in zip(names, scores):
            clean = name.split("__", 1)[-1]
            if clean.startswith("Product_Category_"):
                clean = "Product_Category"
            elif clean.startswith("Store_"):
                clean = "Store"
            totals[clean] = totals.get(clean, 0.0) + float(score)
        return pd.DataFrame({"Feature": list(totals), "Importance": list(totals.values())}).sort_values("Importance", ascending=False)
    except (AttributeError, KeyError, ValueError):
        return pd.DataFrame(columns=["Feature", "Importance"])


def get_best_model_name():
    try:
        return json.loads(INFO_PATH.read_text(encoding="utf-8")).get("best_model", "Selected model")
    except (OSError, ValueError):
        return "Existing Random Forest model"


def best_selling_product(df):
    units = df.groupby("Product_Category")["Units_Sold"].sum()
    return str(units.idxmax()), int(units.max())


def _summary(df, by):
    return (df.groupby(by).agg(Total_Sales=("Sales", "sum"), Average_Sales=("Sales", "mean"),
        Units_Sold=("Units_Sold", "sum"), Transactions=("Sales", "count")).reset_index().round(2))


def sales_summary(df):
    data = df.assign(Month_Label=df["Date"].dt.to_period("M").astype(str))
    best_product, best_units = best_selling_product(df)
    return {"kpis": {"Total sales": float(df["Sales"].sum()), "Average sales": float(df["Sales"].mean()),
        "Total transactions": int(len(df)), "Best-selling product": f"{best_product} ({best_units:,} units)",
        "Period": f"{df['Date'].min():%d %b %Y} to {df['Date'].max():%d %b %Y}"},
        "by_category": _summary(data, "Product_Category").sort_values("Total_Sales", ascending=False).reset_index(drop=True),
        "by_store": _summary(data, "Store").sort_values("Total_Sales", ascending=False).reset_index(drop=True),
        "by_month": _summary(data, "Month_Label").rename(columns={"Month_Label": "Month"}),
        "month_category": _summary(data, ["Month_Label", "Product_Category"]).rename(columns={"Month_Label": "Month"})}


@st.cache_resource(show_spinner="Loading selected ML model...")
def get_model():
    return joblib.load(MODEL_PATH)

@st.cache_data(show_spinner=False)
def get_data():
    return load_data()

@st.cache_data(show_spinner="Evaluating selected model...")
def get_evaluation():
    return evaluate_model(get_model(), get_data())

@st.cache_data(show_spinner=False)
def get_importance():
    return feature_importance(get_model())

@st.cache_data(show_spinner=False)
def get_comparison():
    if COMPARISON_PATH.exists():
        return pd.read_csv(COMPARISON_PATH)
    return pd.DataFrame()
