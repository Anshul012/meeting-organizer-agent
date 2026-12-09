# Not being used

from fastapi import APIRouter, HTTPException

from schemas.meeting_user_mapping_model import (
    MeetingUserMappingCreate,
    MeetingUserMappingUpdate
)

from services.meeting_user_mapping_service import (
    get_meeting_user_mappings,
    get_meeting_user_mapping_by_id,
    create_meeting_user_mapping,
    update_meeting_user_mapping,
    delete_meeting_user_mapping
)

router = APIRouter(
    prefix="/meeting-user-mappings",
    tags=["Meeting User Mapping"]
)
user = "DEV_USER"

# GET - Fetch all meeting user mappings
@router.get("/")
def get_all_meeting_user_mappings():

    try:
        mappings = get_meeting_user_mappings()

        return {
            "success": True,
            "data": mappings
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET - Fetch meeting user mapping by ID
@router.get("/{mapping_id}")
def get_meeting_user_mapping(mapping_id: int):

    try:
        mapping = get_meeting_user_mapping_by_id(mapping_id)

        if mapping is None:
            raise HTTPException(
                status_code=404,
                detail="Meeting user mapping not found"
            )

        return {
            "success": True,
            "data": mapping
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# POST - Create meeting user mapping
@router.post("/meeting-user-mappings", status_code=201)
def add_meeting_user_mapping(mappings: list[MeetingUserMappingCreate]):

    try:
        return create_meeting_user_mapping(
            mappings,
            created_by=user
        )

    except Exception as e:
        print("ERROR WHILE CREATING MAPPING:", str(e))

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

# PUT - Update meeting user mapping
@router.put("/meeting-user-mappings/{mapping_id}")
def update_meeting_user_mapping_api(
    mapping_id: int,
    mapping: MeetingUserMappingUpdate
):

    try:
        result = update_meeting_user_mapping(
            mapping_id,
            mapping,
            updated_by=user
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Meeting user mapping not found"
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

# DELETE - Delete meeting user mapping
@router.delete("/{mapping_id}")
def delete_meeting_user_mapping_api(mapping_id: int):

    try:
        result = delete_meeting_user_mapping(mapping_id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Meeting user mapping not found"
            )

        return {
            "success": True,
            "data": result
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))