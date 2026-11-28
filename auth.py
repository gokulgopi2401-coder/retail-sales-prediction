"""Session authentication for the learning/portfolio application.

This is basic demo authentication, not an enterprise identity provider.
Use Firebase Authentication, Auth0, or Microsoft Entra ID for production.
"""
import hashlib
import hmac
import os
import streamlit as st

HASH_ITERATIONS = 200_000
MAX_FAILED_ATTEMPTS = 5
APP_TITLE = "Retail Intelligence — Sales Prediction System"
ROLE_PAGES = {
    "Admin": ["Sales Analytics Dashboard", "Sales Prediction", "Model Performance", "Download Reports"],
    "User": ["Sales Analytics Dashboard", "Sales Prediction", "Download Reports"],
}
DEFAULT_USERS = {
    "admin": {"role":"Admin", "password_hash":"pbkdf2_sha256$200000$f47d3bf1f466795e05f022362889defa$11214a2a2a356c5c8379259c253895de8896da91d47c6df0fad5914062a1699d"},
    "user": {"role":"User", "password_hash":"pbkdf2_sha256$200000$9da8bd0b1c7b6cb4c1adb952b13369fd$9ede16fca1236ff51b411366ae722efdd21440da1be03fb970512b23e46c06b0"},
}


def hash_password(password: str, salt: bytes | None = None, iterations: int = HASH_ITERATIONS) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def load_users() -> tuple[dict, bool]:
    try:
        configured = {}
        for name, info in st.secrets["users"].items():
            role = info["role"] if info["role"] in ROLE_PAGES else "User"
            configured[str(name).lower()] = {"role":role, "password_hash":info["password_hash"]}
        if configured: return configured, False
    except Exception:
        pass
    return DEFAULT_USERS, True


def check_login(username: str, password: str):
    users, _ = load_users()
    account = users.get(username.strip().lower())
    if account is None:
        verify_password(password, DEFAULT_USERS["user"]["password_hash"])
        return None
    return account["role"] if verify_password(password, account["password_hash"]) else None


def init_session() -> None:
    st.session_state.setdefault("logged_in", False)
    st.session_state.setdefault("username", "")
    st.session_state.setdefault("role", "")
    st.session_state.setdefault("failed_attempts", 0)
    st.session_state.setdefault("history", [])


def is_logged_in() -> bool: return bool(st.session_state.get("logged_in"))
def is_admin() -> bool: return is_logged_in() and st.session_state.get("role") == "Admin"


def logout() -> None:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""
    st.session_state.history = []
    st.rerun()


def login_page() -> None:
    _, center, _ = st.columns([1, 1.35, 1])
    with center:
        st.markdown("<div class='login-shell'><div class='login-logo'><div class='brand-mark'>R</div></div><div class='login-title'>Retail Intelligence</div><div class='login-subtitle'>Sales analytics & prediction workspace</div>", unsafe_allow_html=True)
        if st.session_state.failed_attempts >= MAX_FAILED_ATTEMPTS:
            st.error("Too many failed attempts. Refresh the page to try again.")
            st.markdown("</div>", unsafe_allow_html=True); return
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Password")
            submitted = st.form_submit_button("Sign in to workspace", type="primary", use_container_width=True)
        if submitted:
            role = check_login(username, password)
            if role:
                st.session_state.logged_in = True
                st.session_state.username = username.strip().lower()
                st.session_state.role = role
                st.session_state.failed_attempts = 0
                st.rerun()
            else:
                st.session_state.failed_attempts += 1
        st.markdown("<div class='login-foot'>Protected workspace · Basic demo authentication</div></div>", unsafe_allow_html=True)
