import database as DB
import auth
from getpass import getpass

new_password = getpass("Enter your new admin password: ")
confirm = getpass("Confirm your new password: ")

if new_password != confirm:
    print("Passwords do not match.")
    raise SystemExit

if len(new_password) < 10:
    print("Password must contain at least 10 characters.")
    raise SystemExit

new_hash = auth.hash_password(new_password)

with DB.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET password_hash = %s,
                role = 'Admin',
                status = 'Approved'
            WHERE username = 'admin'
            RETURNING username, password_hash
            """,
            (new_hash,)
        )
        account = cur.fetchone()

if not account:
    print("Admin account not found!")
    raise SystemExit

if auth.verify_password(new_password, account["password_hash"]):
    print("SUCCESS: Admin password updated and verified!")
else:
    print("ERROR: Password verification failed!")