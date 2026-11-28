import streamlit as st
import pandas as pd
import joblib
from datetime import date

st.set_page_config(page_title="Retail Sales Predictor", page_icon="🛍️", layout="centered")
st.title("🛍️ Retail Sales Prediction")
st.write("Estimate retail sales using a machine-learning model trained on historical retail data.")

@st.cache_resource
def load_model():
    return joblib.load("retail_sales_model.pkl")

try:
    model = load_model()
except FileNotFoundError:
    st.error("Model file not found. Run `python train_model.py` first.")
    st.stop()

st.subheader("Enter store and sales details")
store = st.selectbox("Store", ["Store_A", "Store_B", "Store_C", "Store_D", "Store_E"])
category = st.selectbox("Product category", ["Groceries", "Electronics", "Clothing", "Home", "Beauty"])
unit_price = st.number_input("Unit price", min_value=1.0, max_value=5000.0, value=50.0, step=1.0)
promotion = st.selectbox("Promotion active?", ["No", "Yes"])
holiday = st.selectbox("Holiday season?", ["No", "Yes"])
chosen_date = st.date_input("Sales date", value=date.today())

if st.button("Predict sales", type="primary"):
    row = pd.DataFrame([{
        "Store": store,
        "Product_Category": category,
        "Unit_Price": float(unit_price),
        "Promotion": 1 if promotion == "Yes" else 0,
        "Holiday_Season": 1 if holiday == "Yes" else 0,
        "Weekend": 1 if chosen_date.weekday() >= 5 else 0,
        "Month": chosen_date.month,
        "DayOfWeek": chosen_date.weekday()
    }])
    prediction = float(model.predict(row)[0])
    st.success(f"Estimated sales: {prediction:,.2f}")
    st.caption("This is an educational estimate based on the supplied sample dataset, not a guaranteed sales figure.")
