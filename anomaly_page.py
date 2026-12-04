"""Streamlit interface for sales anomaly detection."""
import streamlit as st
import plotly.express as px
import anomaly_detection
import utils as U


def render():
    st.title("Sales Anomaly Detection")
    st.caption("Flag unusually high or low daily sales totals for review.")
    contamination = st.slider("Expected unusual-day proportion", 0.01, 0.15, 0.05, 0.01)
    if st.button("Detect unusual sales", type="primary"):
        try:
            st.session_state["anomaly_result"] = anomaly_detection.detect_anomalies(U.get_data(), contamination)
        except ValueError as exc:
            st.warning(str(exc))
            return
    result = st.session_state.get("anomaly_result")
    if result is not None:
        unusual = result[result["Status"] == "Unusual"]
        a, b = st.columns(2)
        a.metric("Unusual days", len(unusual))
        b.metric("Days analysed", len(result))
        st.plotly_chart(px.scatter(result, x="Date", y="Daily_Sales", color="Status", hover_data=["Anomaly_Score"], title="Daily sales anomalies"), use_container_width=True)
        st.dataframe(unusual, use_container_width=True, hide_index=True)
        st.download_button("Download anomaly results", result.to_csv(index=False), "sales_anomalies.csv", "text/csv")
        st.caption("An anomaly is a statistical flag, not proof of fraud or an error. Review the underlying transactions.")
