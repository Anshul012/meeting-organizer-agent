
from database.database import database_session
from utils.password import hash_password
from utils.password import verify_password
from utils.token import create_access_token
from core.datetime_utils import now_iso


def register_user(user):
    with database_session(commit=True) as connection:
        cursor = connection.cursor()
        # 1. Check whether email already exists
        cursor.execute("""
            SELECT Idpk
            FROM Users
            WHERE Email = ? COLLATE NOCASE
        """, (user.email,))

        existing_user = cursor.fetchone()

        if existing_user:
            raise ValueError("Email is already registered")

        # 2. Hash the password
        hashed_password = hash_password(user.password)

        # 3. Get current timestamp
        current_time = now_iso()

        # 4. Insert user into Users table
        cursor.execute("""
            INSERT INTO Users (
                Name,
                Email,
                PasswordHash,
                IsActive,
                CreatedBy,
                CreatedOn,
                ModifiedBy,
                ModifiedOn
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user.name,
            user.email,
            hashed_password,
            1,
            "SELF_REGISTER",
            current_time,
            None,
            None
        ))

        # 5. Get newly created user ID
        user_id = cursor.lastrowid

        # Return user details without the password hash.
        return {
            "Idpk": user_id,
            "Name": user.name,
            "Email": user.email,
            "IsActive": 1
        }

def login_user(user):
    with database_session() as connection:
        cursor = connection.cursor()
        # 1. Retrieve user using email
        cursor.execute("""
            SELECT
                Idpk,
                Name,
                Email,
                PasswordHash,
                IsActive
            FROM Users
            WHERE Email = ? COLLATE NOCASE
        """, (user.email,))

        existing_user = cursor.fetchone()

        # 2. Check whether user exists
        if not existing_user:
            raise ValueError("Invalid email or password")

        user_id, name, email, password_hash, is_active = existing_user

        # 3. Check whether account is active
        if not is_active:
            raise ValueError("Invalid email or password")

        # 4. Verify password
        if not password_hash or not verify_password(
            user.password,
            password_hash
        ):
            raise ValueError("Invalid email or password")

        # 5. Generate JWT token
        access_token = create_access_token({
            "sub": str(user_id)
        })

        # Return token and user details.
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "Idpk": user_id,
                "Name": name,
                "Email": email
            }
        }
