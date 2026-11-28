"""Download Reports page: CSV and PDF reports built from real calculated values."""
import io
from datetime import datetime

import matplotlib

matplotlib.use("Agg")  # draw charts without a screen
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import auth
import ui
import utils as U


# --------------------------------------------------------------------------- #
# Building blocks
# --------------------------------------------------------------------------- #
def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def _png(fig) -> bytes:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return buffer.getvalue()


def monthly_trend_png(df: pd.DataFrame) -> bytes:
    monthly = df.groupby(df["Date"].dt.to_period("M").dt.to_timestamp())["Sales"].sum()
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(monthly.index, monthly.values, marker="o", color="#2F4F6F")
    ax.set_title("Monthly sales")
    ax.set_ylabel("Total sales")
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    return _png(fig)


def importance_png(importance: pd.DataFrame) -> bytes:
    data = importance.sort_values("Importance")
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.barh(data["Feature"], data["Importance"], color="#2F4F6F")
    ax.set_title("Feature importance")
    ax.grid(alpha=0.3, axis="x")
    return _png(fig)


def actual_vs_predicted_png(frame: pd.DataFrame) -> bytes:
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.scatter(frame["Actual"], frame["Predicted"], s=8, alpha=0.5, color="#2F4F6F")
    low = min(frame["Actual"].min(), frame["Predicted"].min())
    high = max(frame["Actual"].max(), frame["Predicted"].max())
    ax.plot([low, high], [low, high], "--", color="#D97706")
    ax.set_xlabel("Actual")
    ax.set_ylabel("Predicted")
    ax.set_title("Actual vs predicted (test records)")
    ax.grid(alpha=0.3)
    return _png(fig)


def build_pdf(title: str, blocks: list, generated_by: str = "") -> bytes:
    """Create a PDF and return it as bytes.

    blocks = list of tuples:
        ("heading", "text")   section heading
        ("text", "text")      paragraph
        ("table", DataFrame)  table with a header row
        ("image", png_bytes)  picture scaled to the page width
    """
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=styles["Normal"], fontSize=8, leading=10)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)
    heading_style = ParagraphStyle("heading", parent=styles["Heading2"], keepWithNext=1)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm, title=title)
    stamp = datetime.now().strftime("%d %B %Y, %H:%M")
    story = [Paragraph(title, styles["Title"]),
             Paragraph(f"Generated on {stamp}" + (f" by {generated_by}" if generated_by else ""),
                       styles["Normal"]),
             Spacer(1, 0.4 * cm)]

    for kind, content in blocks:
        if kind == "heading":
            story += [Spacer(1, 0.3 * cm), Paragraph(content, heading_style)]
        elif kind == "text":
            story += [Paragraph(content, styles["BodyText"]), Spacer(1, 0.15 * cm)]
        elif kind == "image":
            width, height = ImageReader(io.BytesIO(content)).getSize()
            draw_width = min(doc.width, 14 * cm)
            story += [Image(io.BytesIO(content), width=draw_width,
                            height=draw_width * height / width), Spacer(1, 0.2 * cm)]
        elif kind == "table":
            if content.empty:
                story.append(Paragraph("No data available.", styles["Italic"]))
                continue
            header = [Paragraph(str(c).replace("_", " "), head) for c in content.columns]
            rows = [[Paragraph(_fmt(v), cell) for v in row]
                    for row in content.itertuples(index=False)]
            col_width = doc.width / len(content.columns)
            table = Table([header] + rows, colWidths=[col_width] * len(content.columns),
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
        canvas.drawString(2 * cm, 1.2 * cm, "Retail Intelligence - Sales Prediction System")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def _fmt(value) -> str:
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    return str(value)


def sales_summary_pdf(df: pd.DataFrame, generated_by: str) -> bytes:
    summary = U.sales_summary(df)
    kpis = summary["kpis"]
    return build_pdf("Sales Summary Report", [
        ("heading", "Key figures"),
        ("text", f"Period: {kpis['Period']}<br/>"
                 f"Total sales: {kpis['Total sales']:,.0f}<br/>"
                 f"Average sales per transaction: {kpis['Average sales']:,.2f}<br/>"
                 f"Total transactions: {kpis['Total transactions']:,}<br/>"
                 f"Best-selling product: {kpis['Best-selling product']}"),
        ("image", monthly_trend_png(df)),
        ("heading", "Sales by product category"), ("table", summary["by_category"]),
        ("heading", "Sales by store"), ("table", summary["by_store"]),
        ("heading", "Sales by month"), ("table", summary["by_month"]),
    ], generated_by)


def model_summary_pdf(generated_by: str) -> bytes:
    metrics, frame = U.get_evaluation()
    importance = U.get_importance()
    metric_table = pd.DataFrame({
        "Metric": ["R-squared", "MAE", "RMSE", "Test records", "Training records"],
        "Value": [f"{metrics['R2']:.3f}", f"{metrics['MAE']:.2f}", f"{metrics['RMSE']:.2f}",
                  f"{metrics['Test records']:,}", f"{metrics['Training records']:,}"],
    })
    return build_pdf("Model Performance Summary", [
        ("heading", "Model"),
        ("text", "Random Forest Regressor inside a scikit-learn pipeline, scored on the 20% "
                 "test split of the dataset (random state 42)."),
        ("heading", "Evaluation metrics"), ("table", metric_table),
        ("text", f"The model explains about {metrics['R2'] * 100:.0f}% of the variation in "
                 f"sales. Predictions are on average about {metrics['MAE']:.0f} away from the "
                 "actual value."),
        ("image", actual_vs_predicted_png(frame)),
        ("heading", "Feature importance"),
        ("image", importance_png(importance)),
        ("table", importance.round(4)),
    ], generated_by)


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
def render() -> None:
    df = U.get_data()
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    user = f"{st.session_state.username} ({st.session_state.role})"
    ui.page_header("Reports & exports", "Generate presentation-ready summaries and download analysis outputs.", "REPORTING / DATA EXPORTS")
    summary = U.sales_summary(df)
    k = summary["kpis"]
    ui.kpi_row([
        ("Reporting period", k["Period"], "Dataset coverage"),
        ("Total sales", f"{k['Total sales']:,.0f}", "Full dataset"),
        ("Transactions", f"{k['Total transactions']:,}", "Available records"),
        ("Top category", k["Best-selling product"], "By units sold"),
    ])
    ui.section("Available exports", "Download files generated directly from the dataset, prediction session and model evaluation")
    a,b=st.columns(2,gap="large")
    with a:
        with st.container(border=True):
            st.markdown("#### Sales analytics · CSV")
            st.caption("Monthly, category-level sales totals, averages, units and transaction counts.")
            st.download_button("↓  Download analytics CSV", to_csv(summary["month_category"]), file_name=f"sales_analytics_{stamp}.csv", mime="text/csv", key="dl_sales_csv", use_container_width=True)
    with b:
        with st.container(border=True):
            st.markdown("#### Sales summary · PDF")
            st.caption("Executive summary with key figures, monthly trend and category/store tables.")
            st.download_button("↓  Download summary PDF", sales_summary_pdf(df,user), file_name=f"sales_summary_{stamp}.pdf", mime="application/pdf", key="dl_sales_pdf", use_container_width=True)
    a,b=st.columns(2,gap="large")
    with a:
        with st.container(border=True):
            st.markdown("#### Prediction history · CSV")
            history=pd.DataFrame(st.session_state.history)
            st.caption("Predictions generated during this signed-in session. History is cleared on logout.")
            if history.empty:
                st.info("No predictions in this session yet. Generate a prediction to enable this export.")
            else:
                st.dataframe(history.iloc[::-1].head(5),use_container_width=True,hide_index=True)
                st.download_button("↓  Download prediction history",to_csv(history),file_name=f"prediction_results_{stamp}.csv",mime="text/csv",key="dl_pred_csv",use_container_width=True)
    with b:
        with st.container(border=True):
            st.markdown("#### Model evaluation · PDF / CSV")
            if auth.is_admin():
                st.caption("Evaluation metrics, actual-versus-predicted chart, feature importance and test-record outputs.")
                _,frame=U.get_evaluation()
                x,y=st.columns(2)
                x.download_button("↓  Performance PDF",model_summary_pdf(user),file_name=f"model_performance_{stamp}.pdf",mime="application/pdf",key="dl_model_pdf",use_container_width=True)
                y.download_button("↓  Test results CSV",to_csv(frame.round({"Actual":2,"Predicted":2,"Error":2})),file_name=f"model_test_results_{stamp}.csv",mime="text/csv",key="dl_model_csv",use_container_width=True)
            else:
                st.caption("Model performance exports are restricted to administrator accounts.")
    with st.expander("Preview sales by category"):
        st.dataframe(summary["by_category"],use_container_width=True,hide_index=True)
