"""Retail Intelligence — enterprise-style Streamlit application."""
import streamlit as st
import auth, dashboard, model_performance, prediction, reports, ui
import utils as U

st.set_page_config(page_title=auth.APP_TITLE, page_icon="R", layout="wide", initial_sidebar_state="expanded")
ui.inject_css()
auth.init_session()

PAGES = {
    "Overview": ("▦", dashboard.render),
    "Sales prediction": ("⌁", prediction.render),
    "Model performance": ("◫", model_performance.render),
    "Reports & exports": ("⇩", reports.render),
}


def startup_checks() -> bool:
    if not U.DATA_PATH.exists():
        st.error("retail_sales.csv was not found. Place it beside app.py."); return False
    if not U.MODEL_PATH.exists():
        st.error("retail_sales_model.pkl was not found. Run `python train_model.py`."); return False
    missing = U.check_data(U.get_data())
    if missing:
        st.error(f"Dataset is missing required columns: {missing}"); return False
    try:
        model = U.get_model()
    except Exception as exc:
        st.error("The saved model could not be loaded. Check the scikit-learn version or retrain it.")
        st.caption(str(exc)); return False
    problems = U.check_model(model)
    if problems:
        for problem in problems: st.error(problem)
        return False
    return True


def main() -> None:
    if not startup_checks(): st.stop()
    if not auth.is_logged_in():
        auth.login_page()
        return

    allowed = auth.ROLE_PAGES.get(st.session_state.role, [])
    name_to_page = {"Sales Analytics Dashboard":"Overview", "Sales Prediction":"Sales prediction",
                    "Model Performance":"Model performance", "Download Reports":"Reports & exports"}
    page_to_render = {label: item[1] for label, item in PAGES.items()}
    with st.sidebar:
        ui.brand()
        st.markdown(f"<div class='sidebar-user'><strong>{st.session_state.username}</strong>{st.session_state.role} access · Signed in</div>", unsafe_allow_html=True)
        st.caption("WORKSPACE")
        visible = [name_to_page[p] for p in allowed if p in name_to_page]
        selected = st.radio("Navigation", visible, label_visibility="collapsed", format_func=lambda x: f"{dict((v,k) for k,v in [(v[0],k) for k,v in PAGES.items()]).get(x,'')}  {x}")
        st.divider()
        st.markdown("<span class='status-pill'>● Model online</span>", unsafe_allow_html=True)
        st.caption("Retail Sales Prediction · v1.0")
        if st.button("↪  Sign out", use_container_width=True): auth.logout()
    page_to_render[selected]()

main()
