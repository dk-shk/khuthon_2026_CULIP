from fastapi import APIRouter
from app.core.storage import JsonlStore

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
items_store = JsonlStore("cultural_items")
applications_store = JsonlStore("applications")


@router.get("/coverage")
def coverage():
    items = items_store.read_all()
    return {
        "coverage": [
            {"item_id": it["id"], "title": it["title"], "content_count": it.get("content_count", 0)}
            for it in sorted(items, key=lambda x: x.get("content_count", 0))
        ]
    }


@router.get("/regions")
def regions():
    items = items_store.read_all()
    data: dict[str, dict] = {}
    for it in items:
        r = it.get("region", "unknown")
        if r not in data:
            data[r] = {"region": r, "item_count": 0, "total_content": 0}
        data[r]["item_count"] += 1
        data[r]["total_content"] += it.get("content_count", 0)
    return {"regions": list(data.values())}


@router.get("/categories")
def categories():
    items = items_store.read_all()
    data: dict[str, dict] = {}
    for it in items:
        c = it.get("category", "unknown")
        if c not in data:
            data[c] = {"category": c, "item_count": 0, "total_content": 0}
        data[c]["item_count"] += 1
        data[c]["total_content"] += it.get("content_count", 0)
    return {"categories": list(data.values())}
