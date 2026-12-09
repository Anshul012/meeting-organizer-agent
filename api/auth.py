
import logging

from fastapi import APIRouter, HTTPException, status, Response, Depends
from schemas.auth import UserRegister, UserLogin
from services.auth_service import register_user, login_user
from dependencies.auth import get_current_user
from core.api_errors import internal_server_error

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)
logger = logging.getLogger(__name__)

@router.get("/me")
# Here depends will call the get_current_user function at the time when function evaluate its parameters
def get_logged_in_user(
    current_user: dict = Depends(get_current_user)
):
    return {
        "success": True,
        "data": current_user
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(request: UserRegister):

    try:
        user = register_user(request)

        return {
            "success": True,
            "message": "User registered successfully",
            "data": user
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )

    except Exception:
        raise internal_server_error(logger)


@router.post("/login")
def login(request: UserLogin, response: Response):

    try:
        result = login_user(request)

        # Store JWT in an HttpOnly cookie
        response.set_cookie(
            key="access_token",
            value=result["access_token"],
            httponly=True,
            secure=False,  # True in production with HTTPS
            samesite="lax",
            max_age=1800,  # 30 minutes
            path="/"
        )

        return {
            "success": True,
            "message": "Login successful",
            "data": {
                "user": result["user"]
            }
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )

    except Exception:
        raise internal_server_error(logger)


@router.post("/logout")
def logout(response: Response):

    response.delete_cookie(
        key="access_token",
        path="/",
        httponly=True,
        secure=False,
        samesite="lax"
    )

    return {
        "success": True,
        "message": "Logout successful"
    }