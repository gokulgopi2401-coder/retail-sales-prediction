"""Retail Intelligence — Streamlit application."""
import streamlit as st
import auth, dashboard, model_performance, prediction, reports, ui
import model_comparison, sales_forecast_page, anomaly_page
import utils as U

st.set_page_config(
    page_title=auth.APP_TITLE,
    page_icon="R",
    layout="wide",
    initial_sidebar_state="expanded",
)

ui.inject_css()
auth.init_session()

PAGES = {
    "Overview": ("▦", dashboard.render),
    "Sales prediction": ("⌁", prediction.render),
    "Model performance": ("◫", model_performance.render),
    "Model comparison": ("⚖", model_comparison.render),
    "Sales forecasting": ("↗", sales_forecast_page.render),
    "Anomaly detection": ("◎", anomaly_page.render),
    "Reports & exports": ("⇩", reports.render),
    "User approvals": ("✓", auth.admin_approval_page),
}


def startup_checks():
    if not U.DATA_PATH.exists():
        st.error("retail_sales.csv was not found. Place it beside app.py.")
        return False

    missing = U.check_data(U.get_data())
    if missing:
        st.error(f"Dataset is missing required columns: {missing}")
        return False

    if not U.MODEL_PATH.exists():
        st.warning(
            "No trained ML model was found. Run `py -3.13 train_model.py` "
            "before using Sales Prediction and Model Performance."
        )
        return False

    try:
        problems = U.check_model(U.get_model())
    except Exception as exc:
        st.error("The saved model could not be loaded. Run the training script again.")
        st.caption(str(exc))
        return False

    if problems:
        for problem in problems:
            st.error(problem)
        return False

    return True


def main():
    if not startup_checks():
        st.stop()

    if not auth.is_logged_in():
        auth.login_page()
        return

    allowed = auth.ROLE_PAGES.get(st.session_state.role, [])

    name_to_page = {
        "Sales Analytics Dashboard": "Overview",
        "Sales Prediction": "Sales prediction",
        "Model Performance": "Model performance",
        "Model Comparison": "Model comparison",
        "Sales Forecasting": "Sales forecasting",
        "Anomaly Detection": "Anomaly detection",
        "Download Reports": "Reports & exports",
        "User Approvals": "User approvals",
    }

    page_to_render = {label: item[1] for label, item in PAGES.items()}

    with st.sidebar:
        ui.brand()

        st.markdown(
            f"<div class='sidebar-user'><strong>{st.session_state.username}</strong>"
            f"{st.session_state.role} access · Signed in</div>",
            unsafe_allow_html=True,
        )

        # Sign out stays at the top of the sidebar.
        if st.button(
            "↪  Sign out",
            use_container_width=True,
            key="sidebar_signout_top",
        ):
            auth.logout()

        st.caption("WORKSPACE")

        visible = [name_to_page[p] for p in allowed if p in name_to_page]
        selected = st.radio(
            "Navigation",
            visible,
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown(
            "<span class='status-pill'>● ML workspace</span>",
            unsafe_allow_html=True,
        )
        st.caption("Retail Intelligence · Mini Project")

    page_to_render[selected]()


main()
