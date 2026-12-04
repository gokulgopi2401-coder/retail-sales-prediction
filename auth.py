"""PostgreSQL-backed login, registration, approval and session handling."""
import hashlib
import hmac
import os

import streamlit as st
import database as DB

APP_TITLE = "Retail Intelligence"
HASH_ITERATIONS = 300_000
MAX_FAILED_ATTEMPTS = 5

ROLE_PAGES = {
    "Admin": ["Sales Analytics Dashboard", "Sales Prediction",
              "Model Performance", "Model Comparison", "Sales Forecasting",
              "Anomaly Detection", "Download Reports", "User Approvals"],
    "User": ["Sales Analytics Dashboard", "Sales Prediction", "Sales Forecasting",
             "Anomaly Detection", "Download Reports"],
}


def hash_password(password: str, salt: bytes | None = None,
                  iterations: int = HASH_ITERATIONS) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError, AttributeError):
        return False


def check_login(username: str, password: str):
    """Return approved account role; pending/rejected accounts cannot log in."""
    normalized = username.strip().lower()
    try:
        account = DB.get_user_for_login(normalized)
    except Exception as exc:
        st.error("Unable to connect to the account database. Check DATABASE_URL.")
        st.caption(str(exc))
        return None

    if not account:
        # Perform a dummy hash verification to reduce username-enumeration timing differences.
        verify_password(password, hash_password("not-the-user-password"))
        return None

    if account["status"] != "Approved":
        st.session_state["login_status_message"] = (
            "Your account is awaiting administrator approval."
            if account["status"] == "Pending"
            else "This account has not been approved. Please contact the administrator."
        )
        verify_password(password, account["password_hash"])
        return None

    if verify_password(password, account["password_hash"]):
        st.session_state["login_status_message"] = ""
        return account["role"]
    return None


def init_session() -> None:
    st.session_state.setdefault("logged_in", False)
    st.session_state.setdefault("username", "")
    st.session_state.setdefault("role", "")
    st.session_state.setdefault("failed_attempts", 0)
    st.session_state.setdefault("history", [])
    st.session_state.setdefault("login_status_message", "")


def is_logged_in() -> bool:
    return bool(st.session_state.get("logged_in"))


def is_admin() -> bool:
    return is_logged_in() and st.session_state.get("role") == "Admin"


def logout() -> None:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""
    st.session_state.history = []
    st.session_state.failed_attempts = 0
    st.rerun()


def registration_form() -> None:
    st.subheader("Request an account")
    st.caption("New accounts remain pending until an administrator approves them.")
    with st.form("registration_form", clear_on_submit=True):
        username = st.text_input("Choose a username", max_chars=100)
        email = st.text_input("Email address", max_chars=255)
        password = st.text_input("Create password", type="password")
        confirm = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Submit registration", type="primary")

    if submitted:
        username = username.strip().lower()
        email = email.strip().lower()
        if len(username) < 3 or not username.replace("_", "").replace("-", "").isalnum():
            st.error("Username must be at least 3 characters and contain only letters, numbers, _ or -.")
        elif "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            st.error("Enter a valid email address.")
        elif len(password) < 10:
            st.error("Use a password with at least 10 characters.")
        elif password != confirm:
            st.error("Passwords do not match.")
        else:
            try:
                ok, message = DB.create_user(username, email, hash_password(password))
                (st.success if ok else st.error)(message)
            except Exception as exc:
                st.error("Registration could not be completed. Check the database connection.")
                st.caption(str(exc))


def admin_approval_page() -> None:
    """Render the admin-only pending registration queue."""
    if not is_admin():
        st.error("This page is available to approved administrators only.")
        return

    st.title("User Account Approvals")
    st.caption("Review pending account requests. Decisions are recorded in PostgreSQL.")
    try:
        pending = DB.list_pending_users()
    except Exception as exc:
        st.error("Could not load pending registrations.")
        st.caption(str(exc))
        return

    if not pending:
        st.info("There are no pending registration requests.")
        return

    for account in pending:
        with st.container(border=True):
            st.write(f"**{account['username']}**")
            st.write(account["email"])
            st.caption(f"Requested: {account['created_at']:%d %b %Y, %I:%M %p}")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Approve", key=f"approve_{account['id']}", type="primary"):
                    try:
                        changed = DB.update_user_status(
                            account["id"], "Approved", st.session_state.username
                        )
                        if changed:
                            st.success("Account approved.")
                        st.rerun()
                    except Exception as exc:
                        st.error("Approval failed.")
                        st.caption(str(exc))
            with col2:
                if st.button("Reject", key=f"reject_{account['id']}"):
                    try:
                        changed = DB.update_user_status(
                            account["id"], "Rejected", st.session_state.username
                        )
                        if changed:
                            st.warning("Account rejected.")
                        st.rerun()
                    except Exception as exc:
                        st.error("Rejection failed.")
                        st.caption(str(exc))


def login_page() -> None:
    """Render PostgreSQL-backed login and account registration."""
    try:
        DB.initialize_database()
        DB.ensure_admin_from_secrets()
    except Exception as exc:
        st.error("Cannot initialise the account database. Check DATABASE_URL and database access.")
        st.caption(str(exc))
        return

    # Center the complete authentication experience on the page.
    _, center, _ = st.columns([1, 1.6, 1])
    with center:
        st.markdown(
            """
            <style>
            .login-hero {
                width: 100%; min-height: 190px; margin: 2vh auto 22px;
                padding: 36px 30px 24px; box-sizing: border-box;
                background: #FFFFFF; border: 1px solid #E2E8F0;
                border-radius: 25px; text-align: center;
                box-shadow: 0 18px 48px rgba(22,42,73,.07);
            }
            .login-hero-logo {
                width: 48px; height: 48px; margin: 0 auto 22px;
                display: grid; place-items: center; border-radius: 15px;
                background: linear-gradient(135deg,#60A5FA,#2563EB);
                color: #FFFFFF; font: 800 21px Manrope,sans-serif;
            }
            .login-hero-title { color: #172B4D; font: 800 30px Manrope,sans-serif; margin-bottom: 10px; }
            .login-hero-subtitle { color: #64748B; font: 14px 'DM Sans',sans-serif; }
            .login-error { width: 100%; margin: 12px auto 0; padding: 13px 16px;
                border: 1px solid #FECACA; border-radius: 10px; background: #FEF2F2;
                color: #B91C1C; font: 13px 'DM Sans',sans-serif; }
            div[data-testid="stForm"] {
                width: 100%; box-sizing: border-box; margin: 0 auto;
                padding: 20px; border: 1px solid #D7DEE8; border-radius: 12px;
            }
            </style>
            <div class="login-hero">
                <div class="login-hero-logo">R</div>
                <div class="login-hero-title">Retail Intelligence</div>
                <div class="login-hero-subtitle">Sales analytics &amp; prediction workspace</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        login_tab, register_tab = st.tabs(["Sign in", "Request an account"])
        with login_tab:
            locked = st.session_state.get("failed_attempts", 0) >= MAX_FAILED_ATTEMPTS
            with st.form("login_form", clear_on_submit=False):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", placeholder="Password", type="password")
                submitted = st.form_submit_button(
                    "Sign in to workspace", type="primary", use_container_width=True, disabled=locked
                )

            if st.session_state.get("login_status_message"):
                st.warning(st.session_state.login_status_message)

            if locked:
                st.error("Login temporarily blocked after five incorrect attempts in this session.")
            elif submitted:
                role = check_login(username, password)
                if role:
                    st.session_state.logged_in = True
                    st.session_state.username = username.strip().lower()
                    st.session_state.role = role
                    st.session_state.failed_attempts = 0
                    st.rerun()
                else:
                    st.session_state.failed_attempts += 1
                    st.error("Incorrect username or password." if not st.session_state.login_status_message
                             else st.session_state.login_status_message)

        with register_tab:
            registration_form()

        st.markdown(
            '<div style="text-align:center;color:#8190A5;font-size:12px;margin-top:25px;">'
            'Secure Access · Retail Intelligence Platform</div>',
            unsafe_allow_html=True,
        )

