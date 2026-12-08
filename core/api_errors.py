import logging

from fastapi import HTTPException, status


def internal_server_error(logger: logging.Logger) -> HTTPException:
    logger.exception("Unhandled API error")
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Internal server error"
    )
