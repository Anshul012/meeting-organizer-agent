# This file sets ups the different APIs for the Meeting Table.

import logging

from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import date
from schemas.meeting_model import MeetingCreate, MeetingUpdate
from services.meeting_service import (
    get_meetings,
    get_meeting_by_id,
    create_meeting,
    update_meeting,
    delete_meeting
)
from dependencies.auth import get_current_user
from core.api_errors import internal_server_error
from core.datetime_utils import validate_date_range

logger = logging.getLogger(__name__)

router = APIRouter()


# GET API to fetch all the available meetings for the logged-in user in which he is either a attended or the organizer frame.

@router.get("/meetings")
async def read_meetings(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: dict = Depends(get_current_user)
):
    try:
        # User id returned from the get_current_user function
        user_id = current_user["Idpk"]

        try:
            validate_date_range(start_date, end_date)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            ) from error

        # Calling the function to get the meetings
        meetings = get_meetings(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )

        return {
            "success": True,
            "count": len(meetings),
            "meetings": meetings
        }

    except HTTPException:
        raise

    except Exception:
        raise internal_server_error(logger)


# GET API with the meeting id as a query parameter.
@router.get("/meetings/{meeting_id}")
def get_meeting_by_id_api(
    meeting_id: int,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = get_meeting_by_id(
            meeting_id=meeting_id,
            user_id=current_user["Idpk"]
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Meeting not found"
            )

        return {
            "success": True,
            "data": result
        }

    except HTTPException:
        raise

    except Exception:
        raise internal_server_error(logger)


# POST API to create a new meeting.
@router.post("/meetings", status_code=201)
def add_meeting(
    meeting: MeetingCreate,
    current_user: dict = Depends(get_current_user)
):
    try:
        organizer_id = current_user["Idpk"]

        result = create_meeting(
            meeting=meeting,
            organizer_id=organizer_id
        )

        return {
            "success": True,
            "data": result
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception:
        raise internal_server_error(logger)


# PUT API to update an existing meeting.
@router.put("/meetings/{meeting_id}")
def update_meeting_api(
    meeting_id: int,
    meeting: MeetingUpdate,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = update_meeting(
            meeting_id=meeting_id,
            meeting=meeting,
            user_id=current_user["Idpk"]
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Meeting not found"
            )

        return {
            "success": True,
            "data": result
        }

    except PermissionError as e:
        raise HTTPException(
            status_code=403,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except HTTPException:
        raise

    except Exception:
        raise internal_server_error(logger)


# DELETE - Delete a meeting
@router.delete("/meetings/{meeting_id}")
def delete_meeting_api(
    meeting_id: int,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = delete_meeting(
            meeting_id=meeting_id,
            user_id=current_user["Idpk"]
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Meeting not found"
            )

        return {
            "success": True,
            "data": result
        }

    except PermissionError as e:
        raise HTTPException(
            status_code=403,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except HTTPException:
        raise

    except Exception:
        raise internal_server_error(logger)