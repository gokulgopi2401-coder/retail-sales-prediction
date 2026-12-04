"""Streamlit interface for daily sales forecasting."""
import streamlit as st
import plotly.express as px
import forecasting
import utils as U


def render():
    st.title("Sales Forecasting")
    st.caption("Forecast daily total sales from historical daily sales patterns.")
    horizon = st.radio("Forecast horizon", [7, 30], horizontal=True, format_func=lambda x: f"Next {x} days")
    if st.button("Generate forecast", type="primary"):
        try:
            with st.spinner("Training and generating forecast..."):
                forecast, metrics, history = forecasting.forecast_sales(U.get_data(), horizon)
            st.session_state["sales_forecast_result"] = (forecast, metrics, history)
        except ValueError as exc:
            st.warning(str(exc))
            return
    result = st.session_state.get("sales_forecast_result")
    if result:
        forecast, metrics, history = result
        st.metric("Forecast total", f"{forecast['Forecast_Sales'].sum():,.2f}")
        st.write(f"Chronological validation MAE: **{metrics['MAE']:,.2f}** · RMSE: **{metrics['RMSE']:,.2f}**")
        hist = history.tail(45).rename("Sales").reset_index()
        hist["Type"] = "Historical"
        fut = forecast.rename(columns={"Forecast_Sales": "Sales"}).copy()
        fut["Type"] = "Forecast"
        chart = __import__("pandas").concat([hist, fut], ignore_index=True)
        st.plotly_chart(px.line(chart, x="Date", y="Sales", color="Type", markers=True, title="Historical and forecast daily sales"), use_container_width=True)
        st.dataframe(forecast, use_container_width=True, hide_index=True)
        st.download_button("Download forecast CSV", forecast.to_csv(index=False), "sales_forecast.csv", "text/csv")
