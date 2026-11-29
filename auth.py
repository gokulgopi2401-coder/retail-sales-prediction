"""Login, logout and session handling for Retail Intelligence."""
import hashlib
import hmac
import os

import streamlit as st

HASH_ITERATIONS = 200_000
MAX_FAILED_ATTEMPTS = 5

APP_TITLE = "Retail Intelligence by"

ROLE_PAGES = {
    "Admin": ["Sales Analytics Dashboard", "Sales Prediction",
              "Model Performance", "Download Reports"],
    "User": ["Sales Analytics Dashboard", "Sales Prediction", "Download Reports"],
}

# Demo accounts are retained for local/demo use until Streamlit Secrets are configured.
DEFAULT_USERS = {
    "admin": {
        "role": "Admin",
        "password_hash": "pbkdf2_sha256$200000$f47d3bf1f466795e05f022362889defa$"
                         "11214a2a2a356c5c8379259c253895de8896da91d47c6df0fad5914062a1699d",
    },
    "user": {
        "role": "User",
        "password_hash": "pbkdf2_sha256$200000$9da8bd0b1c7b6cb4c1adb952b13369fd$"
                         "9ede16fca1236ff51b411366ae722efdd21440da1be03fb970512b23e46c06b0",
    },
}


def hash_password(password: str, salt: bytes | None = None,
                  iterations: int = HASH_ITERATIONS) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"),
            bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def load_users() -> tuple[dict, bool]:
    """Return (users, using_demo_accounts)."""
    try:
        configured = {}
        for name, info in st.secrets["users"].items():
            role = info["role"] if info["role"] in ROLE_PAGES else "User"
            configured[str(name).lower()] = {
                "role": role,
                "password_hash": info["password_hash"],
            }
        if configured:
            return configured, False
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


def login_page() -> None:
    """Render login and the contact-admin information screen."""
    st.markdown(
        """
        <style>
        .login-hero {
            max-width: 680px; min-height: 210px; margin: 2vh auto 0;
            padding: 42px 30px 28px; box-sizing: border-box;
            background: #FFFFFF; border: 1px solid #E2E8F0;
            border-radius: 25px; text-align: center;
            box-shadow: 0 18px 48px rgba(22,42,73,.07);
        }
        .login-hero-logo {
            width: 48px; height: 48px; margin: 0 auto 28px;
            display: grid; place-items: center; border-radius: 15px;
            background: linear-gradient(135deg,#60A5FA,#2563EB);
            color: #FFFFFF; font: 800 21px Manrope,sans-serif;
            box-shadow: 0 7px 18px rgba(37,99,235,.24);
        }
        .login-hero-title {
            color: #172B4D; font: 800 30px Manrope,sans-serif;
            margin-bottom: 12px;
        }
        .login-hero-subtitle { color: #64748B; font: 14px 'DM Sans',sans-serif; }
        div[data-testid="stForm"] {
            max-width: 680px; margin: 0 auto; padding: 22px 19px 18px;
            border: 1px solid #D7DEE8; border-radius: 12px;
            background: transparent;
        }
        div[data-testid="stForm"] button[kind="primary"] {
            width: 100%; min-height: 50px; border-radius: 10px;
            background: #2563EB; border-color: #2563EB;
            font-weight: 700;
        }
        .login-error {
            max-width: 680px; box-sizing: border-box;
            margin: 12px auto 0; padding: 13px 16px;
            border: 1px solid #FECACA; border-radius: 10px;
            background: #FEF2F2; color: #B91C1C;
            font: 13px 'DM Sans',sans-serif; line-height: 1.5;
        }
        .access-notice {
            max-width: 680px; box-sizing: border-box;
            margin: 22px auto 0; padding: 28px 24px;
            border: 1px solid #DCE6F4; border-radius: 16px;
            background: #FFFFFF; text-align: center;
            box-shadow: 0 12px 32px rgba(22,42,73,.06);
        }
        .access-notice-icon {
            width: 48px; height: 48px; margin: 0 auto 15px;
            display: grid; place-items: center; border-radius: 14px;
            background: #EFF6FF; color: #2563EB; font-size: 23px;
        }
        .access-notice-title {
            color: #172B4D; font: 800 20px Manrope,sans-serif;
            margin-bottom: 10px;
        }
        .access-notice-copy {
            color: #64748B; font: 14px 'DM Sans',sans-serif;
            line-height: 1.7;
        }
        .login-footer {
            max-width: 680px; margin: 27px auto 0; text-align: center;
            color: #8190A5; font-size: 12px;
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

    st.session_state.setdefault("show_contact_admin", False)

    if st.session_state.show_contact_admin:
        st.markdown(
            """
            <div class="access-notice">
                <div class="access-notice-icon">🔒</div>
                <div class="access-notice-title">Account Registration Restricted</div>
                <div class="access-notice-copy">
                    New user account registration is currently restricted.
                    Please contact the administrator to request access to the
                    Retail Intelligence platform and obtain your login credentials.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _, center, _ = st.columns([1, 1.6, 1])
        with center:
            if st.button("Back to Login", use_container_width=True):
                st.session_state.show_contact_admin = False
                st.rerun()
    else:
        locked = st.session_state.failed_attempts >= MAX_FAILED_ATTEMPTS
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", placeholder="Password", type="password")
            submitted = st.form_submit_button(
                "Sign in to workspace",
                type="primary",
                use_container_width=True,
                disabled=locked,
            )

        error_message = None
        if locked:
            error_message = (
                "Unauthorised access – login temporarily blocked after "
                f"{MAX_FAILED_ATTEMPTS} incorrect attempts in this session."
            )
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
                remaining = MAX_FAILED_ATTEMPTS - st.session_state.failed_attempts
                if remaining > 0:
                    error_message = (
                        "Unauthorised access – incorrect username or password. "
                        f"{remaining} attempt(s) remaining."
                    )
                else:
                    error_message = (
                        "Unauthorised access – too many failed attempts. "
                        "Login is temporarily blocked for this session."
                    )

        if error_message:
            from html import escape
            st.markdown(
                '<div class="login-error" role="alert">'
                + escape(error_message)
                + '</div>',
                unsafe_allow_html=True,
            )

        _, center, _ = st.columns([1, 1.6, 1])
        with center:
            if st.button("+ Request New User Account", use_container_width=True):
                st.session_state.show_contact_admin = True
                st.rerun()

    st.markdown(
        '<div class="login-footer">Secure Access · Retail Intelligence Platform</div>',
        unsafe_allow_html=True,
    )
