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


router = APIRouter()


# GET - Fetch all meetings accessible to the logged-in user

@router.get("/meetings")
async def read_meetings(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: dict = Depends(get_current_user)
):
    try:
        # Get logged-in user's ID from JWT
        user_id = current_user["Idpk"]

        # Validate date range
        if start_date and end_date and start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail="Start date cannot be after end date"
            )

        # Fetch meetings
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

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# GET - Fetch a meeting by ID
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

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# POST - Create a meeting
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

    except Exception as e:
        print("ERROR WHILE CREATING MEETING:", str(e))
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# PUT - Update a meeting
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

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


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

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )