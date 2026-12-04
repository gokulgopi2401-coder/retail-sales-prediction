"""Streamlit page showing the latest training comparison."""
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import auth, ui

METRICS_PATH = Path(__file__).resolve().parent / "model_comparison.csv"
INFO_PATH = Path(__file__).resolve().parent / "best_model_info.json"


def render():
    if not auth.is_admin():
        st.error("This page is available to administrators only.")
        return
    ui.page_header("Model comparison", "Compare three regression algorithms on the same held-out test data.", "MACHINE LEARNING / MODEL SELECTION")
    if not METRICS_PATH.exists():
        st.info("Model comparison has not been generated yet. Run `py -3.13 train_model.py` first.")
        return
    results = pd.read_csv(METRICS_PATH)
    st.dataframe(results.style.format({"MAE": "{:,.2f}", "RMSE": "{:,.2f}", "R2": "{:.3f}"}), use_container_width=True, hide_index=True)
    best = results.sort_values("MAE").iloc[0]
    st.success(f"Selected model: {best['Model']} (lowest MAE)")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(px.bar(results, x="Model", y="MAE", title="MAE comparison — lower is better"), use_container_width=True)
    with right:
        st.plotly_chart(px.bar(results, x="Model", y="RMSE", title="RMSE comparison — lower is better"), use_container_width=True)
    st.caption("All algorithms use the same 80/20 random holdout (random_state=42). Results are educational and depend on the supplied dataset.")
