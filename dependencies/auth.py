
import jwt

from fastapi import HTTPException, status, Cookie

from database.database import get_db_connection
from utils.token import JWT_SECRET_KEY, JWT_ALGORITHM


def get_current_user(
    access_token: str | None = Cookie(default=None)
):

    # Standard authentication error
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials"
    )

    # 1. Check whether cookie exists
    if not access_token:
        raise credentials_exception

    try:
        # 2. Verify JWT signature and expiration
        payload = jwt.decode(
            access_token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM]
        )

        # 3. Extract user ID
        user_id = payload.get("sub")

        if user_id is None:
            raise credentials_exception

        user_id = int(user_id)

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_exception

    # 4. Retrieve authenticated user from database
    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                Idpk,
                Name,
                Email,
                IsActive
            FROM Users
            WHERE Idpk = ?
            AND IsActive = 1
        """, (user_id,))

        user = cursor.fetchone()

        if not user:
            raise credentials_exception

        # 5. Return authenticated user details
        return {
            "Idpk": user[0],
            "Name": user[1],
            "Email": user[2],
            "IsActive": user[3]
        }

    finally:
        connection.close()
