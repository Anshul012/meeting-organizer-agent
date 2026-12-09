#API for the AI agent to communicate with the user.

import logging

from fastapi import APIRouter, HTTPException, Depends, Cookie
from pydantic import BaseModel
from typing import Literal

from agents.calendar_agent import run_agent
from dependencies.auth import get_current_user
from core.api_errors import internal_server_error

router = APIRouter(
    prefix="/agent",
    # tag is used to orgazine the APIs in the FAST API docs
    tags=["Agent"]
)
logger = logging.getLogger(__name__)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AgentRequest(BaseModel):
    prompt: str
    conversation_history: list[ConversationMessage] = []


#End point for the agent to communicate with the user.
#It takes the user prompt and conversation history as input, and returns the agent's response.

@router.post("/chat")
async def chat_with_agent(
    agent_request: AgentRequest,
    access_token: str = Cookie(default=None),
    current_user: dict = Depends(get_current_user)
):

    try:
        agent_response = await run_agent(
            user_prompt=agent_request.prompt,
            # Passing the token because the Fast API that AI agents calls requires authentication.
            access_token=access_token,
            conversation_history=[
                #  this functions converts Pydantic model to python dictionary
                # Appending the message as it comes so that API have full context of the conversation. The API is stateless
                message.model_dump()
                for message in agent_request.conversation_history
            ]
        )

        return {
            "success": True,
            "user_prompt": agent_request.prompt,
            "agent_response": agent_response
        }

    except HTTPException:
        raise

    except Exception:
        raise internal_server_error(logger)
