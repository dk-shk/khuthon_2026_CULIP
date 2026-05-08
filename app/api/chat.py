from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.auth import get_current_user
from app.services.chat_service import chat

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@router.post("")
async def send_message(
    payload: ChatRequest,
    current_user: dict = Depends(get_current_user),
):
    reply = await chat(payload.message)
    return {"reply": reply}
