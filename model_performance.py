"""Admin-only model evaluation using the original held-out test split."""
import plotly.express as px
import streamlit as st
import auth,ui
import utils as U


def render() -> None:
    if not auth.is_admin(): st.error("This page is available to administrators only."); return
    ui.page_header("Model performance","Evaluate how accurately the Random Forest model estimates sales on unseen records.","MODEL GOVERNANCE / EVALUATION")
    metrics,frame=U.get_evaluation(); model=U.get_model()
    ui.kpi_row([("R² score",f"{metrics['R2']:.3f}","Explained variance"),("Mean absolute error",f"{metrics['MAE']:.2f}","Average absolute deviation"),("Root mean squared error",f"{metrics['RMSE']:.2f}","Penalises larger errors")])
    st.markdown(f"<div class='panel' style='margin-top:16px'><span class='status-pill'>Evaluation complete</span><div style='font-size:13px;color:#52627A;margin-top:10px'>Scored against <b>{metrics['Test records']:,}</b> held-out test records · trained on <b>{metrics['Training records']:,}</b> records · 80/20 split with random state 42.</div></div>",unsafe_allow_html=True)
    with st.expander("Understand the evaluation metrics"):
        st.markdown("- **R²:** proportion of sales variation explained by the model. 1.0 is perfect; values closer to 1 are generally better.\n- **MAE:** average absolute prediction error in the same units as sales. Lower is better.\n- **RMSE:** similar to MAE but gives larger errors more weight. Lower is better.")
    left,right=st.columns(2,gap="large")
    with left:
        ui.section("Actual vs predicted","Points closer to the diagonal indicate stronger estimates")
        fig=px.scatter(frame,x="Actual",y="Predicted",opacity=.62,hover_data=["Store","Product_Category"])
        low=float(min(frame.Actual.min(),frame.Predicted.min())); high=float(max(frame.Actual.max(),frame.Predicted.max()))
        fig.add_shape(type="line",x0=low,y0=low,x1=high,y1=high,line=dict(color="#F6B860",dash="dash",width=2))
        ui.show_fig(fig,370)
    with right:
        ui.section("Feature importance","Relative contribution of model inputs")
        try:
            importance=U.get_importance().sort_values("Importance")
            fig=px.bar(importance,x="Importance",y="Feature",orientation="h")
            fig.update_traces(marker_color="#36D6C5")
            ui.show_fig(fig,370)
        except Exception: st.info("Feature importance is not available for this saved model.")
    ui.section("Prediction error distribution","Predicted minus actual sales across the test sample")
    fig=px.histogram(frame,x="Error",nbins=38)
    fig.update_traces(marker_color="#7C8CF8",opacity=.85)
    ui.show_fig(fig,300)
    with st.expander("Model configuration"):
        regressor=model.named_steps["regressor"]
        st.write(f"**Algorithm:** {type(regressor).__name__}  \n**Estimators:** {getattr(regressor,'n_estimators','n/a')}  \n**Input features:** {', '.join(U.FEATURES)}")
        st.caption("The model and evaluation methodology are unchanged by the UI redesign.")
