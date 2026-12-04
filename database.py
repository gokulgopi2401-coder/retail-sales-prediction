"""PostgreSQL access layer for Retail Intelligence."""
import streamlit as st
import psycopg
from psycopg.rows import dict_row


def get_connection():
    """Open a PostgreSQL connection using Streamlit secrets."""
    database_url = st.secrets.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is missing from .streamlit/secrets.toml")
    return psycopg.connect(
        database_url,
        row_factory=dict_row,
        connect_timeout=15,
    )


def initialize_database():
    """Create the project's seven tables if they do not already exist."""
    queries = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id BIGSERIAL PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'User'
                CHECK (role IN ('Admin', 'User')),
            status VARCHAR(20) NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending', 'Approved', 'Rejected')),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            approved_at TIMESTAMPTZ,
            approved_by BIGINT REFERENCES users(id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS stores (
            id BIGSERIAL PRIMARY KEY,
            store_name VARCHAR(100) UNIQUE NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS products (
            id BIGSERIAL PRIMARY KEY,
            product_category VARCHAR(100) UNIQUE NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS customers (
            id BIGSERIAL PRIMARY KEY,
            customer_name VARCHAR(150),
            email VARCHAR(255)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS sales (
            id BIGSERIAL PRIMARY KEY,
            sale_date DATE NOT NULL,
            store_id BIGINT REFERENCES stores(id),
            product_id BIGINT REFERENCES products(id),
            units_sold INTEGER,
            sales_amount NUMERIC(12,2)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS predictions (
            id BIGSERIAL PRIMARY KEY,
            user_id BIGINT REFERENCES users(id),
            store VARCHAR(100),
            category VARCHAR(100),
            unit_price NUMERIC(12,2),
            promotion BOOLEAN,
            sales_date DATE,
            predicted_sales NUMERIC(12,2),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS email_reports (
            id BIGSERIAL PRIMARY KEY,
            recipient VARCHAR(255) NOT NULL,
            subject VARCHAR(255),
            status VARCHAR(30) NOT NULL DEFAULT 'Pending',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """,
    ]
    with get_connection() as conn:
        with conn.cursor() as cur:
            for query in queries:
                cur.execute(query)


def test_connection():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version() AS version")
            return cur.fetchone()["version"]


def create_user(username: str, email: str, password_hash: str):
    """Create a pending user. Return (success, message)."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (username, email, password_hash, role, status)
                    VALUES (%s, %s, %s, 'User', 'Pending')
                    """,
                    (username, email, password_hash),
                )
        return True, "Registration submitted. Wait for administrator approval."
    except psycopg.errors.UniqueViolation:
        return False, "That username or email is already registered."


def get_user_for_login(username: str):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, username, email, password_hash, role, status
                FROM users
                WHERE username = %s
                """,
                (username,),
            )
            return cur.fetchone()


def list_pending_users():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, username, email, created_at
                FROM users
                WHERE status = 'Pending' AND role = 'User'
                ORDER BY created_at ASC
                """
            )
            return cur.fetchall()


def update_user_status(user_id: int, new_status: str, admin_username: str):
    """Approve/reject a pending user and record the acting admin."""
    if new_status not in {"Approved", "Rejected"}:
        raise ValueError("Invalid account status.")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM users WHERE username = %s AND role = 'Admin' AND status = 'Approved'",
                (admin_username,),
            )
            admin = cur.fetchone()
            if not admin:
                raise PermissionError("An approved administrator is required.")

            cur.execute(
                """
                UPDATE users
                SET status = %s,
                    approved_at = CASE WHEN %s = 'Approved' THEN NOW() ELSE NULL END,
                    approved_by = %s
                WHERE id = %s AND role = 'User' AND status = 'Pending'
                RETURNING id
                """,
                (new_status, new_status, admin["id"], user_id),
            )
            return cur.fetchone() is not None


def ensure_admin_from_secrets():
    """
    Create the first admin only when explicit bootstrap values are configured.
    Store a PBKDF2 password hash in secrets; never store a plaintext password.
    """
    try:
        username = str(st.secrets["ADMIN_USERNAME"]).strip().lower()
        email = str(st.secrets["ADMIN_EMAIL"]).strip().lower()
        password_hash = str(st.secrets["ADMIN_PASSWORD_HASH"]).strip()
    except Exception:
        return False

    if not username or not email or not password_hash.startswith("pbkdf2_sha256$"):
        return False

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (username, email, password_hash, role, status, approved_at)
                VALUES (%s, %s, %s, 'Admin', 'Approved', NOW())
                ON CONFLICT (username) DO NOTHING
                """,
                (username, email, password_hash),
            )
    return True
