# APIs for the user table.

import logging

from fastapi import APIRouter, Depends

from core.api_errors import internal_server_error
from dependencies.auth import get_current_user
from services.user_service import get_users


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["Users"])


@router.get("")
def read_users(
    _current_user: dict = Depends(get_current_user)
):
    try:
        users = get_users()
        return {
            "success": True,
            "count": len(users),
            "users": users
        }
    except Exception:
        raise internal_server_error(logger)
