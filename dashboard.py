"""Sales analytics overview — all metrics are calculated from the supplied CSV."""
import plotly.express as px
import streamlit as st
import ui
import utils as U


def render() -> None:
    df = U.get_data()
    ui.page_header("Sales overview", "Monitor revenue, transactions and product performance across your retail network.", "ANALYTICS / OVERVIEW")
    ui.section("Refine dashboard", "Adjust the reporting period and filters. These controls stay visible.")
    c1,c2,c3,c4 = st.columns([1.25,1,1,1])
    first,last = df.Date.min().date(),df.Date.max().date()
    date_range = c1.date_input("Reporting period",value=(first,last),min_value=first,max_value=last)
    all_stores=U.options(df,"Store"); all_categories=U.options(df,"Product_Category")
    stores=c2.multiselect("Stores",all_stores,default=all_stores)
    categories=c3.multiselect("Categories",all_categories,default=all_categories)
    promo=c4.selectbox("Promotion",["All","With promotion","Without promotion"])
    if len(date_range)!=2:
        st.info("Select a start and end date to display analytics."); return
    start,end=date_range
    def apply_filters(data):
        mask=(data.Store.isin(stores)&data.Product_Category.isin(categories)&(data.Date.dt.date>=start)&(data.Date.dt.date<=end))
        if promo=="With promotion": mask &= data.Promotion==1
        elif promo=="Without promotion": mask &= data.Promotion==0
        return data[mask]
    view=apply_filters(df)
    if view.empty:
        st.warning("No records match the selected filters."); return
    best_product,best_units=U.best_selling_product(view)
    ui.kpi_row([
        ("Gross sales",f"{view.Sales.sum():,.0f}","Total sales value"),
        ("Average transaction",f"{view.Sales.mean():,.2f}","Sales per transaction"),
        ("Transactions",f"{len(view):,}",f"Across {view.Store.nunique()} stores"),
        ("Top category",best_product,f"{best_units:,} units sold"),
    ])
    ui.section("Revenue performance","Monthly sales movement for the selected reporting period")
    monthly=view.groupby(view.Date.dt.to_period("M").dt.to_timestamp()).Sales.sum().reset_index()
    fig=px.area(monthly,x="Date",y="Sales",markers=True,labels={"Date":"Month","Sales":"Sales"})
    fig.update_traces(line=dict(width=2.8,color="#36D6C5"),fillcolor="rgba(54,214,197,.10)",marker=dict(size=6))
    ui.show_fig(fig,330)
    left,right=st.columns(2,gap="large")
    with left:
        ui.section("Category contribution","Compare category-level sales performance")
        measure=st.selectbox("Metric",["Total sales","Average sales","Units sold"],label_visibility="collapsed")
        if measure=="Total sales": grouped=view.groupby("Product_Category").Sales.sum()
        elif measure=="Average sales": grouped=view.groupby("Product_Category").Sales.mean()
        else: grouped=view.groupby("Product_Category").Units_Sold.sum()
        data=grouped.sort_values().reset_index(); data.columns=["Category",measure]
        fig=px.bar(data,x=measure,y="Category",orientation="h",text_auto=".3s")
        fig.update_traces(marker_color="#7C8CF8",textposition="outside",cliponaxis=False)
        ui.show_fig(fig,340)
    with right:
        ui.section("Sales distribution","Transaction-level sales spread")
        fig=px.histogram(view,x="Sales",nbins=32,marginal="box",labels={"Sales":"Sales per transaction"})
        fig.update_traces(marker_color="#36D6C5",opacity=.82)
        ui.show_fig(fig,340)
    left,right=st.columns(2,gap="large")
    with left:
        ui.section("Store performance","Total sales by store")
        store_data=view.groupby("Store",as_index=False).Sales.sum().sort_values("Sales",ascending=False)
        fig=px.bar(store_data,x="Store",y="Sales",text_auto=".3s")
        fig.update_traces(marker_color="#60A5FA")
        ui.show_fig(fig,310)
    with right:
        ui.section("Promotion mix","Transactions by promotion status")
        promo_data=view.assign(Promotion_Label=view.Promotion.map({0:"No promotion",1:"Promotion"})).groupby("Promotion_Label",as_index=False).Sales.sum()
        fig=px.pie(promo_data,names="Promotion_Label",values="Sales",hole=.68)
        fig.update_traces(textposition="inside",textinfo="percent+label")
        ui.show_fig(fig,310)
    ui.section("Model validation sample","Actual and predicted values from held-out test records only")
    _,test_frame=U.get_evaluation(); test_view=apply_filters(test_frame)
    if test_view.empty: st.info("No unseen test records match the selected filters.")
    else:
        fig=px.scatter(test_view,x="Actual",y="Predicted",opacity=.62,hover_data=["Store","Product_Category"])
        low=float(min(test_view.Actual.min(),test_view.Predicted.min())); high=float(max(test_view.Actual.max(),test_view.Predicted.max()))
        fig.add_shape(type="line",x0=low,y0=low,x1=high,y1=high,line=dict(color="#F6B860",dash="dash",width=2))
        ui.show_fig(fig,360)
        st.caption(f"{len(test_view):,} held-out records shown. Points closer to the dashed line indicate more accurate estimates.")
    with st.expander("Explore filtered transaction data"):
        st.dataframe(view.drop(columns=["Month","DayOfWeek"],errors="ignore"),use_container_width=True,hide_index=True)
        st.caption(f"{len(view):,} records match the current filters.")
