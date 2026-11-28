"""Helper functions for the Retail Store Sales Prediction app.

This file contains no Streamlit code, so every function can be tested on its own.
"""
from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "retail_sales_model.pkl"
DATA_PATH = BASE_DIR / "retail_sales.csv"
HISTORY_PATH = BASE_DIR / "prediction_history.csv"

STORES = ["Store_A", "Store_B", "Store_C", "Store_D", "Store_E"]
CATEGORIES = ["Groceries", "Electronics", "Clothing", "Home", "Beauty"]
HOLIDAY_MONTHS = {10, 11, 12}  # same definition as the training data
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Must match the features used in train_model.py
FEATURES = ["Store", "Product_Category", "Unit_Price", "Promotion",
            "Holiday_Season", "Weekend", "Month", "DayOfWeek"]

HISTORY_COLUMNS = ["Time", "User", "Store", "Category", "Unit_Price",
                   "Promotion", "Sales_Date", "Predicted_Sales"]


# --------------------------------------------------------------------------- #
# Data and model
# --------------------------------------------------------------------------- #
def load_data() -> pd.DataFrame:
    """Read the sales CSV and add the same Month / DayOfWeek columns used in training."""
    df = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    df["Month"] = df["Date"].dt.month
    df["DayOfWeek"] = df["Date"].dt.dayofweek
    return df


def load_model():
    return joblib.load(MODEL_PATH)


def price_range(category: str, df: pd.DataFrame) -> tuple[float, float]:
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
    }])


# --------------------------------------------------------------------------- #
# Model performance
# --------------------------------------------------------------------------- #
def get_test_results(model, df: pd.DataFrame):
    """Recreate the 80/20 split from train_model.py (random_state=42) and score the model.

    Returns (metrics dict, DataFrame with Actual / Predicted / Error columns).
    """
    X = df[FEATURES]
    y = df["Sales"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42)
    predictions = model.predict(X_test)

    metrics = {
        "MAE": float(mean_absolute_error(y_test, predictions)),
        "RMSE": float(mean_squared_error(y_test, predictions) ** 0.5),
        "R2": float(r2_score(y_test, predictions)),
        "Test records": int(len(y_test)),
        "Training records": int(len(y_train)),
    }
    results = pd.DataFrame({
        "Actual": y_test.values,
        "Predicted": predictions,
    })
    results["Error"] = results["Predicted"] - results["Actual"]
    return metrics, results


def feature_importance(model) -> pd.DataFrame:
    """Importance of each original input (one-hot columns are added back together)."""
    names = model.named_steps["preprocessor"].get_feature_names_out()
    scores = model.named_steps["regressor"].feature_importances_

    totals: dict[str, float] = {}
    for name, score in zip(names, scores):
        clean = name.split("__", 1)[-1]          # remove 'categorical__' / 'numeric__'
        if clean.startswith("Product_Category_"):
            clean = "Product_Category"
        elif clean.startswith("Store_"):
            clean = "Store"
        totals[clean] = totals.get(clean, 0.0) + float(score)

    out = pd.DataFrame({"Feature": list(totals), "Importance": list(totals.values())})
    return out.sort_values("Importance", ascending=False).reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Sales summary (used by the Reports page)
# --------------------------------------------------------------------------- #
def sales_summary(df: pd.DataFrame) -> dict:
    data = df.assign(Month_Label=df["Date"].dt.to_period("M").astype(str))

    def summarise(column):
        table = (data.groupby(column)["Sales"]
                 .agg(Total_Sales="sum", Average_Sales="mean", Records="count")
                 .reset_index())
        return table.round(2)

    by_category = summarise("Product_Category").sort_values("Total_Sales", ascending=False)
    by_store = summarise("Store").sort_values("Total_Sales", ascending=False)
    by_month = summarise("Month_Label").rename(columns={"Month_Label": "Month"})

    month_category = (data.groupby(["Month_Label", "Product_Category"])["Sales"]
                      .agg(Total_Sales="sum", Average_Sales="mean", Records="count")
                      .reset_index()
                      .rename(columns={"Month_Label": "Month"})
                      .round(2))

    kpis = {
        "Total sales": float(df["Sales"].sum()),
        "Average sale": float(df["Sales"].mean()),
        "Records": int(len(df)),
        "Top category": str(by_category.iloc[0]["Product_Category"]),
    }
    return {"kpis": kpis, "by_category": by_category.reset_index(drop=True),
            "by_store": by_store.reset_index(drop=True), "by_month": by_month,
            "month_category": month_category}


# --------------------------------------------------------------------------- #
# Prediction history (saved to a CSV file so it survives restarts)
# --------------------------------------------------------------------------- #
def save_prediction(record: dict) -> None:
    row = pd.DataFrame([record], columns=HISTORY_COLUMNS)
    row.to_csv(HISTORY_PATH, mode="a", header=not HISTORY_PATH.exists(), index=False)


def load_history() -> pd.DataFrame:
    if not HISTORY_PATH.exists():
        return pd.DataFrame(columns=HISTORY_COLUMNS)
    return pd.read_csv(HISTORY_PATH)


# --------------------------------------------------------------------------- #
# CSV and PDF export
# --------------------------------------------------------------------------- #
def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def _format_value(value) -> str:
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    return str(value)


def build_pdf(title: str, blocks: list, generated_by: str = "") -> bytes:
    """Create a simple PDF report and return it as bytes.

    `blocks` is a list of tuples:
        ("heading", "text")  - section heading
        ("text", "text")     - normal paragraph
        ("table", DataFrame) - table with header row
    """
    styles = getSampleStyleSheet()
    cell_style = ParagraphStyle("cell", parent=styles["Normal"], fontSize=8, leading=10)
    head_style = ParagraphStyle("head", parent=cell_style, fontName="Helvetica-Bold",
                                textColor=colors.white)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm, title=title)
    stamp = datetime.now().strftime("%d %B %Y, %H:%M")
    subtitle = f"Generated on {stamp}" + (f" by {generated_by}" if generated_by else "")

    story = [Paragraph(title, styles["Title"]),
             Paragraph(subtitle, styles["Normal"]),
             Spacer(1, 0.5 * cm)]

    for kind, content in blocks:
        if kind == "heading":
            story += [Spacer(1, 0.3 * cm), Paragraph(content, styles["Heading2"])]
        elif kind == "text":
            story += [Paragraph(content, styles["BodyText"]), Spacer(1, 0.2 * cm)]
        elif kind == "table":
            if content.empty:
                story.append(Paragraph("No data available.", styles["Italic"]))
                continue
            header = [Paragraph(str(c).replace("_", " "), head_style) for c in content.columns]
            rows = [[Paragraph(_format_value(v), cell_style) for v in row]
                    for row in content.itertuples(index=False)]
            width = doc.width / len(content.columns)
            table = Table([header] + rows, colWidths=[width] * len(content.columns),
                          repeatRows=1)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F4F6F")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F0F3F6")]),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            story += [table, Spacer(1, 0.3 * cm)]

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(2 * cm, 1.2 * cm, "Retail Store Sales Prediction")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
