CREATE_MEETING_TOOL = {
    "type": "function",
    "function": {
        "name": "create_meeting",
        "description": (
            "User this function when there is a need to create a neew meeting."
            "The logged in user will be the organizer. Inputs like Meeting name, attendies and start and end time are mandatory"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "meeting_name": {
                    "type": "string",
                    "description": "Name of the meeting"
                },
                "start_time": {
                    "type": "string",
                    "description": "Meeting start time in ISO 8601 format"
                },
                "end_time": {
                    "type": "string",
                    "description": "Meeting end time in ISO 8601 format"
                },
                "description": {
                    "type": "string",
                    "description": "Meeting description"
                },
                "participants": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of participant email addresses"
                }
            },
            "required": [
                "meeting_name",
                "start_time",
                "end_time",
                "participants"
            ]
        }
    }
}

GET_MEETINGS_TOOL = {
    "type": "function",
    "function": {
        "name": "get_meetings",
        "description": (
            "Retrieve meetings accessible to the currently logged-in user. "
            "This includes meetings organized by the user and meetings "
            "where the user is a participant. "
            "Use date filters when the user asks for meetings on a "
            "specific date or within a date range. "
            "If no date filters are provided, retrieve all accessible meetings."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "start_date": {
                    "type": "string",
                    "description": (
                        "Optional start date in YYYY-MM-DD format. "
                        "Use this to retrieve meetings from this date onwards."
                    )
                },
                "end_date": {
                    "type": "string",
                    "description": (
                        "Optional end date in YYYY-MM-DD format. "
                        "Use this to retrieve meetings up to and including this date."
                    )
                }
            },
            "required": [],
            "additionalProperties": False
        }
    }
}

GET_USERS_TOOL = {
    "type": "function",
    "function": {
        "name": "get_users",
        "description": (
            "Retrieve the names and email addresses of users in the "
            "directory. Use this when the user asks who is registered or "
            "when you need to identify an attendee's exact email address."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        }
    }
}

DELETE_MEETING_TOOL = {
    "type": "function",
    "function": {
        "name": "delete_meeting",
        "description": (
            "Delete a meeting by its meeting ID. "
            "Use this only when the user explicitly requests deletion. "
            "If the meeting is not uniquely identified, ask the user "
            "which meeting they want to delete."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "meeting_id": {
                    "type": "integer",
                    "description": "The ID of the meeting to delete."
                }
            },
            "required": ["meeting_id"],
            "additionalProperties": False
        }
    }
}
