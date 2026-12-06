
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
        - Answer meeting management questions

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
                "tools": [CREATE_MEETING_TOOL],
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
