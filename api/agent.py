
from fastapi import APIRouter, HTTPException, Depends, Cookie
from pydantic import BaseModel
from typing import Literal

from agents.calendar_schedular_agent import run_agent
from dependencies.auth import get_current_user

router = APIRouter(
    prefix="/agent",
    tags=["Agent"]
)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AgentRequest(BaseModel):
    prompt: str
    conversation_history: list[ConversationMessage] = []


@router.post("/chat")
async def chat_with_agent(
    agent_request: AgentRequest,
    access_token: str = Cookie(default=None),
    current_user: dict = Depends(get_current_user)
):

    try:
        agent_response = await run_agent(
            user_prompt=agent_request.prompt,
            access_token=access_token,
            conversation_history=[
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

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
