from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.auth import get_current_user
from app.services.chat_service import chat as chat_with_ai

router = APIRouter(prefix="/ai", tags=["ai"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@router.post("/chat")
async def chat(payload: ChatRequest, current_user: dict = Depends(get_current_user)):
    reply = await chat_with_ai(payload.message)
    return {"reply": reply}
