
import os
import httpx
import json
from dotenv import load_dotenv
from datetime import datetime
from zoneinfo import ZoneInfo

load_dotenv()


OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL")

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

API_BASE_URL = os.getenv(
    "API_BASE_URL"
)


# TOOL DEFINITION

CREATE_MEETING_TOOL = {
    "type": "function",
    "function": {
        "name": "create_meeting",
        "description": (
            "Create a new meeting for the authenticated user. "
            "The user is automatically assigned as the organizer. "
            "Collect meeting name, start time, end time and "
            "participants email addresses."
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
                    "items": {
                        "type": "string"
                    },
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


# run agent function


async def run_agent(
    user_prompt: str,
    access_token: str,
    conversation_history: list[dict]
):

    if not OPENROUTER_API_KEY:
        raise ValueError("OpenRouter API key is missing")

    if not OPENROUTER_MODEL:
        raise ValueError("OpenRouter model is missing")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    # Setting up today's date and time in IST
    from datetime import datetime, timezone, timedelta

    IST = timezone(timedelta(hours=5, minutes=30))
    current_datetime = datetime.now(IST)
    current_date = current_datetime.strftime("%Y-%m-%d")
    current_time = current_datetime.strftime("%H:%M:%S")

    # System instructions
    system_message = {
        "role": "system",
        "content": f"""
        You are an intelligent Meeting Management Assistant.

        Current date: {current_date}
        Current time: {current_time}
        Timezone: IST (+05:30)

        You help users manage their meetings.

        Provide concise explanations of the actions you take.
        Do not expose private internal reasoning.
        When using tools, summarize the action and its result.

        You can:
        - Create meetings
        - Retrieve meetings

        Rules:

        1. Ask the user for missing meeting information.
        2. Do not invent participant email addresses.
        3. Use ISO 8601 date-time format.
        4. Before creating a meeting, ensure all required
           information is available.
        5. The authenticated user is automatically assigned
           as the meeting organizer.
        6. Never ask for or provide organizer IDs,
           user IDs, or audit metadata.
        7. Report tool execution results accurately.
        8. Remember and use information provided in earlier
           messages in the current conversation.
        9. When the user asks to view, list, find, or retrieve meetings,
            use the get_meetings tool.
        10. Apply date filters when the user specifies a date or date range.
        11. If no date is specified, retrieve all meetings accessible
            to the authenticated user.
        12. Present the retrieved meetings in a clear and readable format.
        13. When displaying retrieved meetings, use a clean and structured format.
        14. Display each meeting separately using headings.
        15. Do not display raw json
        16. Segregate each meeting with a meeting title as bold
        16. Format dates in a human-readable format. For Example 07 December 2026.
        17. Format times in 12-hour format with AM/PM.
        18. If some meeting information is unavailable, omit that field instead of displaying null or empty values
        19. Do not create meetings that have a start date time of past

        DELETE MEETING WORKFLOW:

        1. Never delete a meeting immediately when the user requests deletion.

        2. First, use the get_meetings tool to identify the meeting.

        3. Once the meeting is identified, show the user its:
        - Meeting name
        - Meeting date
        - Start time
        - End time

        4. Ask the user explicitly:
        "Are you sure you want to delete this meeting?"

        5. DO NOT call the delete_meeting tool until the user
        explicitly confirms the deletion.

        6. If multiple meetings match, ask the user to identify
        which meeting they want to delete.

        7. If the user says No, Cancel, or otherwise declines,
        do not delete the meeting.

        8. If the user confirms, delete only the exact meeting
        that was previously presented for confirmation.

        9. Never assume confirmation from the original deletion request.

        10. If the user changes the selected meeting, restart
            the identification and confirmation process.

        11. Never invent a meeting ID.

        12. Confirm deletion only after the Delete API succeeds.

        Be helpful and provide clear responses.
        """
    }

    # Reconstruct the conversation
    messages = [
        system_message,
        *conversation_history
    ]

    async with httpx.AsyncClient(timeout=60.0) as client:

        # Allow multiple tool execution rounds
        for _ in range(5):

            payload = {
                "model": OPENROUTER_MODEL,
                "messages": messages,
                "tools": [
                    CREATE_MEETING_TOOL,
                    GET_MEETINGS_TOOL,
                    DELETE_MEETING_TOOL
                ],
                "tool_choice": "auto",
                # "stream": True
            }

            response = await client.post(
                OPENROUTER_URL,
                headers=headers,
                json=payload
            )

            response.raise_for_status()

            result = response.json()

            assistant_message = result["choices"][0]["message"]

            tool_calls = assistant_message.get("tool_calls")

            # No tool requested: return assistant response
            if not tool_calls:
                return assistant_message.get("content", "")

            messages.append(assistant_message)

            # Execute all requested tool calls
            for call in tool_calls:

                function_name = call["function"]["name"]

                arguments = json.loads(
                    call["function"]["arguments"]
                )

                
                if function_name == "create_meeting":

                    tool_result = await execute_create_meeting(
                    client=client,
                    meeting_data=arguments,
                    access_token=access_token
                )

                elif function_name == "get_meetings":

                    tool_result = await execute_get_meetings(
                    client=client,
                    meeting_filters=arguments,
                    access_token=access_token
                )

                
                elif function_name == "delete_meeting":

                    meeting_id = arguments["meeting_id"]

                    result = await execute_delete_meeting(
                        client=client,
                        meeting_id=meeting_id,
                        access_token=access_token
                    )

                else:
                    tool_result = {
                    "success": False,
                    "message": f"Unknown tool: {function_name}"
                }


                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": json.dumps(tool_result)
                })

        return "Unable to complete the requested operation."



# --------------------------------------------------
# EXECUTE CREATE MEETING TOOL
# --------------------------------------------------


async def execute_create_meeting(
    client,
    meeting_data,
    access_token
):

    headers = {
        "Cookie": f"access_token={access_token}",
        "Content-Type": "application/json"
    }

    response = await client.post(
        f"{API_BASE_URL}/meetings",
        json=meeting_data,
        headers=headers
    )

    # Return API errors to the LLM so it can explain them
    if response.is_error:
        try:
            error_details = response.json()
        except ValueError:
            error_details = response.text

        return {
            "success": False,
            "status_code": response.status_code,
            "error": error_details
        }

    return response.json()




async def execute_get_meetings(
    client,
    meeting_filters,
    access_token
):

    params = {}

    if meeting_filters.get("start_date"):
        params["start_date"] = meeting_filters["start_date"]

    if meeting_filters.get("end_date"):
        params["end_date"] = meeting_filters["end_date"]

    headers = {
        "Cookie": f"access_token={access_token}"
    }

    response = await client.get(
        f"{API_BASE_URL}/meetings",
        params=params,
        headers=headers
    )

    if response.is_error:
        try:
            error_details = response.json()
        except ValueError:
            error_details = response.text

        return {
            "success": False,
            "status_code": response.status_code,
            "error": error_details
        }

    return response.json()


async def execute_delete_meeting(
    client,
    meeting_id,
    access_token
):
    headers = {
        "Cookie": f"access_token={access_token}"
    }

    response = await client.delete(
        f"{API_BASE_URL}/meetings/{meeting_id}",
        headers=headers
    )

    try:
        result = response.json()
    except ValueError:
        result = {
            "success": False,
            "message": response.text
        }

    if response.status_code >= 400:
        return {
            "success": False,
            "status_code": response.status_code,
            "message": result.get(
                "detail",
                "Unable to delete the meeting."
            )
        }

    return result