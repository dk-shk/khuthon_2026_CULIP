from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.api.auth import get_current_user
from app.core.storage import JsonlStore
from app.services.factcheck_service import check_facts

router = APIRouter(prefix="/factcheck", tags=["factcheck"])
items_store = JsonlStore("cultural_items")
factchecks_store = JsonlStore("fact_checks")


class FactCheckRequest(BaseModel):
    item_id: str = Field(min_length=1)
    text: str = Field(min_length=1, max_length=5000)


@router.post("")
async def run_factcheck(
    payload: FactCheckRequest,
    current_user: dict = Depends(get_current_user),
):
    item = items_store.find_by_id(payload.item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    result = await check_facts(item, payload.text)
    saved = factchecks_store.append({
        "item_id": payload.item_id,
        "creator_id": current_user["id"],
        "input_text": payload.text,
        "result": result,
    })
    return {"fact_check": saved}


@router.get("/history")
def get_history(current_user: dict = Depends(get_current_user)):
    records = factchecks_store.find_by_field("creator_id", current_user["id"])
    return {"history": records}
