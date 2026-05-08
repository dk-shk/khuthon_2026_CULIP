from fastapi import APIRouter, Depends, HTTPException, status
from app.api.auth import get_current_user
from app.core.storage import JsonlStore
from app.services.briefing_service import generate_briefing

router = APIRouter(prefix="/items", tags=["briefings"])
items_store = JsonlStore("cultural_items")
briefings_store = JsonlStore("briefings")


def _latest_briefing(item_id: str) -> dict | None:
    briefings = briefings_store.find_by_field("item_id", item_id)
    if not briefings:
        return None
    return sorted(briefings, key=lambda r: r.get("created_at", ""))[-1]


@router.get("/{item_id}/briefing")
def get_briefing(item_id: str):
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    briefing = _latest_briefing(item_id)
    if briefing is None:
        raise HTTPException(status_code=404, detail="Briefing not yet generated")
    return {"briefing": briefing}


@router.post("/{item_id}/briefing/regenerate", status_code=201)
async def regenerate_briefing(
    item_id: str,
    current_user: dict = Depends(get_current_user),
):
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.get("provider_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only provider can regenerate briefing")
    briefing_data = await generate_briefing(item)
    saved = briefings_store.append(briefing_data)
    return {"briefing": saved}
