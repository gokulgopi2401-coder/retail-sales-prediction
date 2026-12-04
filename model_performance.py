"""Admin-only evaluation page for the selected regression model."""
import plotly.express as px
import streamlit as st
import auth, ui
import utils as U


def render() -> None:
    if not auth.is_admin():
        st.error("This page is available to administrators only.")
        return
    ui.page_header("Model performance", "Evaluate the selected regression model on held-out records.", "MODEL GOVERNANCE / EVALUATION")
    metrics, frame = U.get_evaluation()
    model = U.get_model()
    model_name = U.get_best_model_name()
    ui.kpi_row([("Selected model", model_name, "Lowest MAE in comparison"),
                ("R² score", f"{metrics['R2']:.3f}", "Explained variance"),
                ("Mean absolute error", f"{metrics['MAE']:,.2f}", "Lower is better"),
                ("Root mean squared error", f"{metrics['RMSE']:,.2f}", "Lower is better")])
    st.caption(f"Evaluated on {metrics['Test records']:,} held-out records; trained on {metrics['Training records']:,} records.")
    left, right = st.columns(2, gap="large")
    with left:
        ui.section("Actual vs predicted", "Points closer to the diagonal indicate stronger estimates")
        fig = px.scatter(frame, x="Actual", y="Predicted", opacity=.62, hover_data=["Store", "Product_Category"])
        low = float(min(frame.Actual.min(), frame.Predicted.min()))
        high = float(max(frame.Actual.max(), frame.Predicted.max()))
        fig.add_shape(type="line", x0=low, y0=low, x1=high, y1=high, line=dict(dash="dash", width=2))
        ui.show_fig(fig, 370)
    with right:
        ui.section("Feature importance", "Available for tree-based selected models")
        importance = U.get_importance()
        if importance.empty:
            st.info("Tree feature importance is unavailable for the selected algorithm.")
        else:
            fig = px.bar(importance.sort_values("Importance"), x="Importance", y="Feature", orientation="h")
            ui.show_fig(fig, 370)
    ui.section("Prediction error distribution", "Predicted minus actual sales")
    ui.show_fig(px.histogram(frame, x="Error", nbins=38), 300)
    with st.expander("Understand the metrics"):
        st.markdown("- **MAE:** average absolute error, in sales units. Lower is better.\n- **RMSE:** penalises larger errors. Lower is better.\n- **R²:** proportion of target variation explained; it can be negative if the model performs worse than predicting the test-set mean.")
