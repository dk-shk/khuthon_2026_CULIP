from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.auth import get_current_user
from app.core.storage import JsonlStore

router = APIRouter(prefix="/items", tags=["items"])
items_store = JsonlStore("cultural_items")
briefings_store = JsonlStore("briefings")


class CulturalItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=30)
    region: str = Field(min_length=1, max_length=30)
    description: str = Field(min_length=1, max_length=3000)
    tags: list[str] = Field(default_factory=list)
    budget: str | None = None
    min_subscribers: int = 0
    reference_facts: list[str] = Field(default_factory=list)
    nearby_spots: list[str] = Field(default_factory=list)
    start_date: str | None = None
    end_date: str | None = None


class CulturalItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    category: str | None = Field(default=None, min_length=1, max_length=30)
    region: str | None = Field(default=None, min_length=1, max_length=30)
    description: str | None = Field(default=None, min_length=1, max_length=3000)
    tags: list[str] | None = None
    budget: str | None = None
    min_subscribers: int | None = None
    reference_facts: list[str] | None = None
    nearby_spots: list[str] | None = None
    start_date: str | None = None
    end_date: str | None = None
    status: Literal["active", "inactive"] | None = None


def _latest_briefing(item_id: str) -> dict | None:
    briefings = briefings_store.find_by_field("item_id", item_id)
    if not briefings:
        return None
    return sorted(briefings, key=lambda row: row.get("created_at", ""))[-1]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_item(
    payload: CulturalItemCreate,
    current_user: dict = Depends(get_current_user),
):
    item = items_store.append(
        {
            **payload.model_dump(),
            "provider_id": current_user["id"],
            "content_count": 0,
            "status": "active",
        }
    )
    try:
        from app.services.briefing_service import generate_briefing

        briefing_data = await generate_briefing(item)
        briefings_store.append(briefing_data)
    except Exception:
        pass  # briefing failure must not block item creation
    return {"item": item}


@router.get("")
def list_items(
    region: str | None = None,
    category: str | None = None,
    sort: Literal["coverage_asc", "coverage_desc", "created_desc"] | None = None,
    search: str | None = None,
):
    items = items_store.read_all()
    if region is not None:
        items = [item for item in items if item.get("region") == region]
    if category is not None:
        items = [item for item in items if item.get("category") == category]
    if search is not None:
        keyword = search.lower()
        items = [
            item for item in items
            if keyword in item.get("title", "").lower()
            or keyword in item.get("description", "").lower()
            or any(keyword in tag.lower() for tag in item.get("tags", []))
        ]

    if sort == "coverage_asc":
        items.sort(key=lambda item: item.get("content_count", 0))
    elif sort == "coverage_desc":
        items.sort(key=lambda item: item.get("content_count", 0), reverse=True)
    elif sort == "created_desc":
        items.sort(key=lambda item: item.get("created_at", ""), reverse=True)

    return {"items": items}


@router.get("/recommended")
async def recommended_items(current_user: dict = Depends(get_current_user)):
    from app.core.storage import JsonlStore as _S
    from app.services.recommendation_service import ai_recommend_items

    items = [i for i in items_store.read_all() if i.get("status") == "active"]

    user_tags = set(
        current_user.get("category_tags", [])
        + current_user.get("preferred_content_types", [])
    )
    user_region = current_user.get("region", "")

    def rule_score(item):
        tag_match = len(user_tags & (set(item.get("tags", [])) | {item.get("category", "")}))
        region_match = 1 if item.get("region") == user_region else 0
        return tag_match * 2 + region_match

    candidates = sorted(items, key=rule_score, reverse=True)[:20]

    yt_profiles = _S("youtube_profiles").find_by_field("creator_id", current_user["id"])
    yt_profile = yt_profiles[-1] if yt_profiles else {}

    try:
        recommended = await ai_recommend_items(current_user, yt_profile, candidates)
    except Exception:
        recommended = candidates[:5]

    return {"items": recommended}


@router.get("/feed")
def creator_feed(current_user: dict = Depends(get_current_user)):
    items = [i for i in items_store.read_all() if i.get("status") == "active"]
    user_tags = set(
        current_user.get("category_tags", [])
        + current_user.get("preferred_content_types", [])
    )
    subscriber_count = current_user.get("follower_count", 0) or 0

    def _sub_tier(count: int) -> int:
        if count < 1_000: return 0
        if count < 10_000: return 1
        if count < 100_000: return 2
        if count < 1_000_000: return 3
        return 4

    _tier_labels = ["천명 미만", "천명대", "만명대", "십만명대", "백만명 이상"]
    user_tier = _sub_tier(subscriber_count)

    apps_store = JsonlStore("applications")
    app_counts: dict[str, int] = {}
    for a in apps_store.read_all():
        iid = a.get("item_id")
        if iid:
            app_counts[iid] = app_counts.get(iid, 0) + 1

    groups = []

    # 구독자 규모 기반
    range_items = sorted(
        [i for i in items if abs(_sub_tier(i.get("min_subscribers", 0)) - user_tier) <= 1],
        key=lambda i: app_counts.get(i["id"], 0), reverse=True,
    )[:5]
    if range_items:
        groups.append({
            "group_id": "subscriber_range",
            "title": f"구독자 {_tier_labels[user_tier]} 유튜버가 많이 찾아요!",
            "items": range_items,
        })

    # 카테고리 태그 기반
    if user_tags:
        tag_items = sorted(
            [i for i in items if (set(i.get("tags", [])) | {i.get("category", "")}) & user_tags],
            key=lambda i: app_counts.get(i["id"], 0), reverse=True,
        )[:5]
        main_tag = next(iter(user_tags))
        if tag_items:
            groups.append({
                "group_id": "category_match",
                "title": f"{main_tag} 콘텐츠 유튜버가 많이 찾아요!",
                "items": tag_items,
            })

    # 트렌딩 (항상 포함)
    trending = sorted(items, key=lambda i: app_counts.get(i["id"], 0), reverse=True)[:5]
    groups.append({
        "group_id": "trending",
        "title": "요즘 크리에이터들이 많이 지원해요!",
        "items": trending,
    })

    return {"feed": groups}


@router.get("/my")
def my_items(
    status: Literal["active", "inactive"] | None = None,
    current_user: dict = Depends(get_current_user),
):
    items = [
        item for item in items_store.read_all()
        if item.get("provider_id") == current_user["id"]
    ]
    if status is not None:
        items = [item for item in items if item.get("status") == status]
    items.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    all_apps = JsonlStore("applications").read_all()
    app_counts = {}
    for app in all_apps:
        item_id = app.get("item_id")
        if item_id:
            app_counts[item_id] = app_counts.get(item_id, 0) + 1

    items = [
        {**item, "applicant_count": app_counts.get(item["id"], 0)}
        for item in items
    ]
    return {"items": items}


@router.get("/my/stats")
def my_item_stats(current_user: dict = Depends(get_current_user)):
    provider_items = [
        item for item in items_store.read_all()
        if item.get("provider_id") == current_user["id"]
    ]
    item_ids = {item["id"] for item in provider_items}
    applications = [
        app for app in JsonlStore("applications").read_all()
        if app.get("item_id") in item_ids
    ]
    return {
        "total_items": len(provider_items),
        "active_items": sum(1 for item in provider_items if item.get("status") == "active"),
        "inactive_items": sum(1 for item in provider_items if item.get("status") == "inactive"),
        "total_applicants": len(applications),
        "approved_applicants": sum(
            1 for app in applications
            if app.get("status") == "approved"
        ),
    }


@router.get("/{item_id}")
def get_item(item_id: str):
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"item": {**item, "briefing": _latest_briefing(item_id)}}


@router.put("/{item_id}")
def update_item(
    item_id: str,
    payload: CulturalItemUpdate,
    current_user: dict = Depends(get_current_user),
):
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.get("provider_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only provider can update this item")

    updates = payload.model_dump(exclude_unset=True)
    updated_item = items_store.update(item_id, updates)
    return {"item": updated_item}


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: str, current_user: dict = Depends(get_current_user)):
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.get("provider_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only provider can delete this item")

    items_store.delete(item_id)
