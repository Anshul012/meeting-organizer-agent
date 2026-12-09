
import httpx
import json

from core.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    OPENROUTER_URL
)
from agents.meeting_tool_client import (
    execute_create_meeting,
    execute_delete_meeting,
    execute_get_meetings,
    execute_get_users
)
from agents.system_prompt import get_system_prompt
from agents.tool_definitions import (
    CREATE_MEETING_TOOL,
    DELETE_MEETING_TOOL,
    GET_MEETINGS_TOOL,
    GET_USERS_TOOL
)


# This function will be called by the Fast API agent Endpoint.
# In this we will invoke the OpenRouter Agent with the API

async def run_agent(
    user_prompt: str,
    access_token: str,
    conversation_history: list[dict]
):

    if not OPENROUTER_API_KEY:
        raise ValueError("OpenRouter API key is missing")

    if not OPENROUTER_MODEL:
        raise ValueError("OpenRouter model is missing")

    total_llm_iterations = 10

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    # Getting the system prompt
    system_message = get_system_prompt()

    # Creating the conversations message.
    # It appends the system propmt and all the conversation history via list unpacking.
    # and the prompt that comes from the user
    messages = [
        system_message,
        *conversation_history,
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    # Asyn HTTP call with 60 seconds as the threshold for timeout
    async with httpx.AsyncClient(timeout=60.0) as client:

        # Agentic loop will run for 10 iterations to allow the LLM to call tools and get results.
        for _ in range(total_llm_iterations):

            payload = {
                "model": OPENROUTER_MODEL,
                "messages": messages,
                "tools": [
                    CREATE_MEETING_TOOL,
                    GET_MEETINGS_TOOL,
                    GET_USERS_TOOL,
                    DELETE_MEETING_TOOL
                ],
                "tool_choice": "auto",
                # "stream": True
            }

            # Invoking the agent via post call to the open router API 
            response = await client.post(
                OPENROUTER_URL,
                headers=headers,
                json=payload
            )

            # Will raise exception if the response generates an error
            response.raise_for_status()

            result = response.json()

            assistant_message = result["choices"][0]["message"]

            tool_calls = assistant_message.get("tool_calls")

            # if no tools is required for the agent call then simply return the response 
            if not tool_calls:
                return assistant_message.get("content", "")

            messages.append(assistant_message)

            # Determining the tool call and executing the corresponding function based on the tool name.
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

                elif function_name == "get_users":

                    tool_result = await execute_get_users(
                        client=client,
                        access_token=access_token
                    )

                
                elif function_name == "delete_meeting":

                    meeting_id = arguments["meeting_id"]

                    tool_result = await execute_delete_meeting(
                        client=client,
                        meeting_id=meeting_id,
                        access_token=access_token
                    )
                # If no tool found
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