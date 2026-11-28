"""Shared data and model functions used by all pages.

Nothing here changes the trained model or its input features. The feature list
below is the same one used in train_model.py, and check_model() verifies that
the saved model still expects exactly these columns.
"""
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "retail_sales_model.pkl"
DATA_PATH = BASE_DIR / "retail_sales.csv"

HOLIDAY_MONTHS = {10, 11, 12}  # same definition as the training data
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Columns the CSV must contain
DATA_COLUMNS = ["Date", "Store", "Product_Category", "Unit_Price", "Promotion",
                "Holiday_Season", "Weekend", "Units_Sold", "Sales"]
# Columns the model expects (must match train_model.py)
FEATURES = ["Store", "Product_Category", "Unit_Price", "Promotion",
            "Holiday_Season", "Weekend", "Month", "DayOfWeek"]


# --------------------------------------------------------------------------- #
# Loading and checking
# --------------------------------------------------------------------------- #
def load_data() -> pd.DataFrame:
    """Read the sales CSV and add the Month / DayOfWeek columns used in training."""
    df = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    df["Month"] = df["Date"].dt.month
    df["DayOfWeek"] = df["Date"].dt.dayofweek
    return df


def check_data(df: pd.DataFrame) -> list:
    """Return a list of required columns that are missing from the data."""
    return [c for c in DATA_COLUMNS if c not in df.columns]


def check_model(model) -> list:
    """Return a list of problems if the model does not expect the app's features."""
    expected = getattr(model, "feature_names_in_", None)
    if expected is None:
        return []  # older model without stored names: cannot check
    expected = list(expected)
    problems = []
    missing = [c for c in expected if c not in FEATURES]
    extra = [c for c in FEATURES if c not in expected]
    if missing:
        problems.append(f"The model expects columns the app does not provide: {missing}")
    if extra:
        problems.append(f"The app provides columns the model does not use: {extra}")
    return problems


def options(df: pd.DataFrame, column: str) -> list:
    """Sorted unique values of a column (for drop-down lists)."""
    return sorted(df[column].dropna().unique().tolist())


def price_range(df: pd.DataFrame, category: str) -> tuple:
    """Lowest and highest unit price seen for a category in the data."""
    prices = df.loc[df["Product_Category"] == category, "Unit_Price"]
    return float(prices.min()), float(prices.max())


def build_row(store, category, unit_price, promotion, chosen_date) -> pd.DataFrame:
    """One-row table in exactly the format the model was trained on."""
    return pd.DataFrame([{
        "Store": store,
        "Product_Category": category,
        "Unit_Price": float(unit_price),
        "Promotion": int(promotion),
        "Holiday_Season": int(chosen_date.month in HOLIDAY_MONTHS),
        "Weekend": int(chosen_date.weekday() >= 5),
        "Month": chosen_date.month,
        "DayOfWeek": chosen_date.weekday(),
    }])[FEATURES]


# --------------------------------------------------------------------------- #
# Model evaluation (always calculated from the real test split)
# --------------------------------------------------------------------------- #
def evaluate_model(model, df: pd.DataFrame):
    """Recreate the 80/20 split from train_model.py (random_state=42) and score the model.

    Returns (metrics dict, DataFrame of test records with Actual / Predicted / Error).
    """
    X = df[FEATURES]
    y = df["Sales"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42)
    predictions = model.predict(X_test)

    metrics = {
        "R2": float(r2_score(y_test, predictions)),
        "MAE": float(mean_absolute_error(y_test, predictions)),
        "RMSE": float(mean_squared_error(y_test, predictions) ** 0.5),
        "Test records": int(len(y_test)),
        "Training records": int(len(y_train)),
    }

    frame = df.loc[X_test.index, ["Date", "Store", "Product_Category", "Promotion"]].copy()
    frame["Actual"] = y_test.values
    frame["Predicted"] = predictions
    frame["Error"] = frame["Predicted"] - frame["Actual"]
    return metrics, frame


def feature_importance(model) -> pd.DataFrame:
    """Importance of each original input (one-hot columns are added back together)."""
    names = model.named_steps["preprocessor"].get_feature_names_out()
    scores = model.named_steps["regressor"].feature_importances_

    totals = {}
    for name, score in zip(names, scores):
        clean = name.split("__", 1)[-1]  # remove 'categorical__' / 'numeric__'
        if clean.startswith("Product_Category_"):
            clean = "Product_Category"
        elif clean.startswith("Store_"):
            clean = "Store"
        totals[clean] = totals.get(clean, 0.0) + float(score)

    table = pd.DataFrame({"Feature": list(totals), "Importance": list(totals.values())})
    return table.sort_values("Importance", ascending=False).reset_index(drop=True)


def best_selling_product(df: pd.DataFrame):
    """Product category with the most units sold, and that number of units."""
    units = df.groupby("Product_Category")["Units_Sold"].sum()
    return str(units.idxmax()), int(units.max())


# --------------------------------------------------------------------------- #
# Sales summary tables (used by the Reports page)
# --------------------------------------------------------------------------- #
def _summary(df: pd.DataFrame, by) -> pd.DataFrame:
    table = (df.groupby(by)
             .agg(Total_Sales=("Sales", "sum"), Average_Sales=("Sales", "mean"),
                  Units_Sold=("Units_Sold", "sum"), Transactions=("Sales", "count"))
             .reset_index())
    return table.round(2)


def sales_summary(df: pd.DataFrame) -> dict:
    data = df.assign(Month_Label=df["Date"].dt.to_period("M").astype(str))
    best_product, best_units = best_selling_product(df)

    return {
        "kpis": {
            "Total sales": float(df["Sales"].sum()),
            "Average sales": float(df["Sales"].mean()),
            "Total transactions": int(len(df)),
            "Best-selling product": f"{best_product} ({best_units:,} units)",
            "Period": f"{df['Date'].min():%d %b %Y} to {df['Date'].max():%d %b %Y}",
        },
        "by_category": _summary(data, "Product_Category").sort_values("Total_Sales", ascending=False).reset_index(drop=True),
        "by_store": _summary(data, "Store").sort_values("Total_Sales", ascending=False).reset_index(drop=True),
        "by_month": _summary(data, "Month_Label").rename(columns={"Month_Label": "Month"}),
        "month_category": _summary(data, ["Month_Label", "Product_Category"]).rename(columns={"Month_Label": "Month"}),
    }


# --------------------------------------------------------------------------- #
# Cached versions for Streamlit (files are read and scored only once)
# --------------------------------------------------------------------------- #
@st.cache_resource(show_spinner="Loading model...")
def get_model():
    return joblib.load(MODEL_PATH)


@st.cache_data(show_spinner=False)
def get_data() -> pd.DataFrame:
    return load_data()


@st.cache_data(show_spinner="Evaluating model...")
def get_evaluation():
    return evaluate_model(get_model(), get_data())


@st.cache_data(show_spinner=False)
def get_importance() -> pd.DataFrame:
    return feature_importance(get_model())
