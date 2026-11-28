"""Interactive sales estimation using the original trained Random Forest model."""
from datetime import date,datetime
import pandas as pd
import plotly.express as px
import streamlit as st
import ui
import utils as U

MIN_DATE=date(2000,1,1); MAX_DATE=date(2100,12,31)


def validate_inputs(store,category,unit_price,chosen_date,stores,categories,low,high):
    errors,warnings=[],[]
    if store not in stores: errors.append("Choose a valid store.")
    if category not in categories: errors.append("Choose a valid product category.")
    if unit_price is None or unit_price<=0: errors.append("Unit price must be greater than zero.")
    elif unit_price<.5*low or unit_price>2*high:
        errors.append(f"The price is far outside the observed range for {category} ({low:,.0f}–{high:,.0f}). Enter a value closer to this range.")
    elif not low<=unit_price<=high:
        warnings.append(f"The entered price is outside the observed range ({low:,.0f}–{high:,.0f}); this estimate may be less reliable.")
    if chosen_date is None or not MIN_DATE<=chosen_date<=MAX_DATE: errors.append("Choose a valid sales date.")
    return errors,warnings


def render() -> None:
    df=U.get_data(); model=U.get_model()
    ui.page_header("Sales prediction","Configure a retail scenario and generate an estimate with the trained Random Forest model.","PREDICTIVE ANALYTICS / SALES ESTIMATOR")
    stores=U.options(df,"Store"); categories=U.options(df,"Product_Category")
    left,right=st.columns([1.35,.85],gap="large")
    with left:
        with st.container(border=True):
            ui.section("Scenario configuration","Set the store, category, price and trading conditions")
            a,b=st.columns(2)
            store=a.selectbox("Store location",stores)
            category=b.selectbox("Product category",categories)
            low,high=U.price_range(df,category)
            unit_price=a.number_input("Unit price",min_value=0.0,max_value=5000.0,value=float(round((low+high)/2,2)),step=1.0,key=f"price_{category}",help=f"Observed range: {low:,.0f} to {high:,.0f}")
            chosen_date=b.date_input("Sales date",value=date.today(),min_value=MIN_DATE,max_value=MAX_DATE)
            promotion=st.toggle("Promotion active",value=False,help="Compare the selected scenario with and without a promotion.")
            if chosen_date:
                weekend=chosen_date.weekday()>=5; holiday=chosen_date.month in U.HOLIDAY_MONTHS
                st.markdown(f"<div class='panel'><span class='status-pill'>{'Weekend' if weekend else 'Weekday'}</span> &nbsp; <span class='status-pill'>{'Holiday season' if holiday else 'Regular season'}</span><div style='color:#64748B;font-size:11px;margin-top:8px'>{chosen_date:%A, %d %B %Y} · Calendar features are derived automatically.</div></div>",unsafe_allow_html=True)
            errors,warnings=validate_inputs(store,category,unit_price,chosen_date,stores,categories,low,high)
            for msg in errors: st.error(msg)
            for msg in warnings: st.warning(msg)
            predict=st.button("Generate sales prediction  →",type="primary",use_container_width=True,disabled=bool(errors))
    with right:
        with st.container(border=True):
            ui.section("Model inputs","Features passed to the prediction pipeline")
            st.markdown(f"**Store**  \n{store}")
            st.markdown(f"**Category**  \n{category}")
            st.markdown(f"**Unit price**  \n{unit_price:,.2f}")
            st.markdown(f"**Promotion**  \n{'Active' if promotion else 'Inactive'}")
            st.markdown(f"**Date**  \n{chosen_date:%d %b %Y}")
            st.divider()
            st.caption("Weekend and holiday-season indicators are calculated from the selected date. The trained model's eight input features are unchanged.")
    if predict and not errors:
        row=U.build_row(store,category,unit_price,promotion,chosen_date)
        try:
            estimate=float(model.predict(row)[0])
            alternative=row.copy(); alternative["Promotion"]=0 if promotion else 1
            alternative_estimate=float(model.predict(alternative)[0])
        except Exception as exc:
            st.error("The model could not generate a prediction. Verify that the saved model matches this application.")
            st.caption(str(exc)); return
        record={"Time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"User":st.session_state.username,"Store":store,"Product_Category":category,"Unit_Price":float(unit_price),"Promotion":"Yes" if promotion else "No","Sales_Date":chosen_date.isoformat(),"Weekend":"Yes" if chosen_date.weekday()>=5 else "No","Holiday_Season":"Yes" if chosen_date.month in U.HOLIDAY_MONTHS else "No","Predicted_Sales":round(estimate,2)}
        st.session_state.history.append(record)
        category_avg=float(df.loc[df.Product_Category==category,"Sales"].mean()); store_avg=float(df.loc[df.Store==store,"Sales"].mean())
        ui.section("Prediction output","Estimated sales value and comparison with historical averages")
        ui.kpi_row([("Predicted sales",f"{estimate:,.2f}",f"{store} · {category}"),("vs category average",f"{(estimate/category_avg-1)*100:+.1f}%",f"Reference: {category_avg:,.2f}"),("vs store average",f"{(estimate/store_avg-1)*100:+.1f}%",f"Reference: {store_avg:,.2f}")])
        ui.section("Promotion scenario analysis","Model comparison with the promotion flag switched on and off")
        with_promo=estimate if promotion else alternative_estimate; without_promo=alternative_estimate if promotion else estimate
        c1,c2=st.columns([1.6,1],gap="large")
        with c1:
            chart=pd.DataFrame({"Scenario":["Without promotion","With promotion"],"Estimated sales":[without_promo,with_promo]})
            fig=px.bar(chart,x="Scenario",y="Estimated sales",text_auto=",.2f",color="Scenario",color_discrete_sequence=["#7C8CF8","#36D6C5"])
            fig.update_layout(showlegend=False); fig.update_traces(textposition="outside")
            ui.show_fig(fig,300)
        with c2:
            st.metric("Estimated promotion effect",f"{with_promo-without_promo:+,.2f}")
            st.caption("Same scenario with only the promotion input changed. Small differences may be model noise.")
            st.download_button("Download prediction CSV",pd.DataFrame([record]).to_csv(index=False).encode(),file_name="prediction_result.csv",mime="text/csv",use_container_width=True)
        st.caption("Educational estimate based on a synthetic dataset. It is not a guaranteed sales outcome.")
    if st.session_state.history:
        with st.expander(f"Prediction history · {len(st.session_state.history)} records"):
            st.dataframe(pd.DataFrame(st.session_state.history).iloc[::-1],use_container_width=True,hide_index=True)
