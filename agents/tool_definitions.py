CREATE_MEETING_TOOL = {
    "type": "function",
    "function": {
        "name": "create_meeting",
        "description": (
            "User this function when there is a need to create a neew meeting."
            "The logged in user will be the organizer. Inputs like Meeting name, attendies and start and end time are mandatory before proceeding"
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
            "Call this tool when there is a need to retrieve certian details against a meeting or when there is a need to fetch all the meetings"
            "Never display the primary key or the metadata of the meeting to the user"
            "If asked spcifically then only give those fields which are asked by the user"
            "If not asked then provide the Meeting Name, Start Time, End Time, Organizer name and description of the meeting along with the name of the participants and the organizer of the meeting"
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
            "Call this tool when there is a need to retrieve the list of users."
            "Do not expose primary key or the metadata of the table to the end user."
            "Only display the names and the email addresses of the users to the end user."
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
            "Use this tool when there is a need to delete a specific meeting."
            "Use this only when the user explicitly requests deletion."
            "If the meeting is not uniquely identified, ask the user which meeting they want to delete."
            "Delete only after user confirms, no need to delete the meeting if the user does not specifically asks for"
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
