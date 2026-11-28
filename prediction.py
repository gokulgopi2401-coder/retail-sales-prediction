"""Sales Prediction page.

Uses the existing trained Random Forest pipeline exactly as it is. The input
row is built with utils.build_row(), which produces the same eight columns the
model was trained on.
"""
from datetime import date, datetime

import pandas as pd
import plotly.express as px
import streamlit as st

import ui
import utils as U

MIN_DATE = date(2000, 1, 1)
MAX_DATE = date(2100, 12, 31)


def validate_inputs(store, category, unit_price, chosen_date, stores, categories, low, high):
    """Return (errors, warnings). Errors block the prediction; warnings do not."""
    errors, warnings = [], []
    if store not in stores:
        errors.append("Choose a store from the list.")
    if category not in categories:
        errors.append("Choose a product category from the list.")
    if unit_price is None or unit_price <= 0:
        errors.append("Unit price must be greater than zero.")
    elif unit_price < 0.5 * low or unit_price > 2 * high:
        errors.append(f"A unit price of {unit_price:,.2f} is far outside the range seen for "
                      f"{category} ({low:,.0f} to {high:,.0f}), so the model cannot give a "
                      "meaningful estimate. Enter a price closer to that range.")
    elif not (low <= unit_price <= high):
        warnings.append(f"A unit price of {unit_price:,.2f} is outside the range seen for "
                        f"{category} in the data ({low:,.0f} to {high:,.0f}). "
                        "The estimate may be less reliable.")
    if chosen_date is None or not (MIN_DATE <= chosen_date <= MAX_DATE):
        errors.append("Choose a valid sales date.")
    return errors, warnings


def render() -> None:
    df = U.get_data()
    model = U.get_model()
    ui.page_header("Sales Prediction",
                   "Enter a scenario and the Random Forest model estimates the sales value.")

    stores = U.options(df, "Store")
    categories = U.options(df, "Product_Category")

    with st.container(border=True):
        c1, c2 = st.columns(2)
        store = c1.selectbox("Store", stores)
        category = c2.selectbox("Product category", categories)

        low, high = U.price_range(df, category)
        unit_price = c1.number_input(
            "Unit price", min_value=0.0, max_value=5000.0,
            value=float(round((low + high) / 2, 2)), step=1.0,
            key=f"price_{category}",
            help=f"Typical range for {category}: {low:,.0f} to {high:,.0f}")
        chosen_date = c2.date_input("Sales date", value=date.today(),
                                    min_value=MIN_DATE, max_value=MAX_DATE)
        promotion = st.toggle("Promotion active", value=False)

        if chosen_date is not None:
            is_weekend = chosen_date.weekday() >= 5
            is_holiday = chosen_date.month in U.HOLIDAY_MONTHS
            st.caption(f"{U.DAY_NAMES[chosen_date.weekday()]}, {chosen_date:%d %B %Y} | "
                       f"Weekend: {'Yes' if is_weekend else 'No'} | "
                       f"Holiday season (Oct-Dec): {'Yes' if is_holiday else 'No'}. "
                       "These two are set automatically from the date.")

        errors, warnings = validate_inputs(store, category, unit_price, chosen_date,
                                           stores, categories, low, high)
        for message in errors:
            st.error(message)
        for message in warnings:
            st.warning(message)

        predict = st.button(
            "Generate Sales Prediction",
            type="primary",
            disabled=bool(errors),
            use_container_width=True
        )

    if predict and not errors:
        row = U.build_row(store, category, unit_price, promotion, chosen_date)

        try:
            with st.spinner("Generating sales prediction..."):
                prediction = float(model.predict(row)[0])

                other = row.copy()
                other["Promotion"] = 0 if promotion else 1
                other_prediction = float(model.predict(other)[0])

            st.success("Sales prediction generated successfully!")

        except Exception as exc:
            st.error("Unable to generate sales prediction.")
            st.caption(
                "Check that the saved model matches the app and that the model "
                "dependencies are installed."
            )
            st.caption(f"Technical details: {exc}")
            return

        record = {
            "Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "User": st.session_state.username,
            "Store": store,
            "Product_Category": category,
            "Unit_Price": float(unit_price),
            "Promotion": "Yes" if promotion else "No",
            "Sales_Date": chosen_date.isoformat(),
            "Weekend": "Yes" if chosen_date.weekday() >= 5 else "No",
            "Holiday_Season": "Yes" if chosen_date.month in U.HOLIDAY_MONTHS else "No",
            "Predicted_Sales": round(prediction, 2),
        }
        st.session_state.history.append(record)

        category_avg = float(df.loc[df["Product_Category"] == category, "Sales"].mean())
        store_avg = float(df.loc[df["Store"] == store, "Sales"].mean())
        st.subheader("Prediction result")
        ui.kpi_row([
            ("Predicted sales", f"{prediction:,.2f}", f"{store} | {category}"),
            (f"vs {category} average", f"{(prediction / category_avg - 1) * 100:+.1f}%",
             f"average is {category_avg:,.2f}"),
            (f"vs {store} average", f"{(prediction / store_avg - 1) * 100:+.1f}%",
             f"average is {store_avg:,.2f}"),
        ])
        st.write("")

        with_promo = prediction if promotion else other_prediction
        without_promo = other_prediction if promotion else prediction
        st.subheader("Promotion what-if")
        left, right = st.columns([2, 1])
        with left:
            chart = pd.DataFrame({"Scenario": ["Without promotion", "With promotion"],
                                  "Predicted sales": [without_promo, with_promo]})
            fig = px.bar(chart, x="Scenario", y="Predicted sales", text_auto=",.2f",
                         color="Scenario")
            fig.update_layout(showlegend=False)
            ui.show_fig(fig, height=300)
        with right:
            st.metric("Estimated promotion effect", f"{with_promo - without_promo:+,.2f}")
            st.caption("Same store, category, price and date, with the promotion switched on "
                       "and off. Small differences can be noise in the model.")

        st.download_button("Download this prediction (CSV)",
                           pd.DataFrame([record]).to_csv(index=False).encode("utf-8"),
                           file_name="prediction_result.csv", mime="text/csv")
        st.caption("Educational estimate from a synthetic dataset, not a guaranteed sales figure.")

    if st.session_state.history:
        with st.expander(f"Predictions in this session ({len(st.session_state.history)})"):
            st.dataframe(pd.DataFrame(st.session_state.history).iloc[::-1], hide_index=True)
