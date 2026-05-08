from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from app.api.auth import get_current_user
from app.core.storage import JsonlStore
from app.services.scoring_service import calculate_score

router = APIRouter(tags=["applications"])
items_store = JsonlStore("cultural_items")
applications_store = JsonlStore("applications")
users_store = JsonlStore("users")
youtube_profiles_store = JsonlStore("youtube_profiles")


class ApplyRequest(BaseModel):
    message: str = Field(default="", max_length=1000)


class ApplicationCreate(BaseModel):
    post_id: str = Field(min_length=1)


class ReviewRequest(BaseModel):
    status: Literal["approved", "rejected"]


def _frontend_status(app_record: dict, submitted_app_ids: set[str]) -> str:
    if app_record.get("id") in submitted_app_ids:
        return "completed"
    if app_record.get("status") == "approved":
        return "in_progress"
    return "applied"


def _application_response(app_record: dict, item: dict | None, status_value: str) -> dict:
    return {
        "application_id": app_record["id"],
        "post_id": app_record.get("item_id"),
        "status": status_value,
        "post": {
            "title": item.get("title", "") if item else "",
            "subtitle": item.get("description", "") if item else "",
            "reward": item.get("budget", "") if item else "",
            "deadline": item.get("end_date", "") if item else "",
            "thumbnail_url": item.get("thumbnail_url", "") if item else "",
        },
        "created_at": app_record.get("created_at", ""),
    }


@router.post("/items/{item_id}/apply", status_code=201)
def apply_to_item(
    item_id: str,
    payload: ApplyRequest,
    current_user: dict = Depends(get_current_user),
):
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")

    existing = [
        a for a in applications_store.find_by_field("item_id", item_id)
        if a.get("creator_id") == current_user["id"]
    ]
    if existing:
        raise HTTPException(status_code=409, detail="Already applied")

    scored = calculate_score(current_user, item)
    app_record = applications_store.append({
        "item_id": item_id,
        "creator_id": current_user["id"],
        "status": "pending",
        "score": scored["score"],
        "score_breakdown": scored["breakdown"],
        "message": payload.message,
        "reviewed_at": None,
    })
    return {"application": app_record}


@router.post("/applications", status_code=201)
def create_application(
    payload: ApplicationCreate,
    current_user: dict = Depends(get_current_user),
):
    item = items_store.find_by_id(payload.post_id)
    if item is None:
        raise HTTPException(status_code=404, detail="공고를 찾을 수 없습니다")

    existing = [
        a for a in applications_store.find_by_field("item_id", payload.post_id)
        if a.get("creator_id") == current_user["id"]
    ]
    if existing:
        raise HTTPException(status_code=409, detail="이미 신청한 공고입니다")

    scored = calculate_score(current_user, item)
    app_record = applications_store.append({
        "item_id": payload.post_id,
        "creator_id": current_user["id"],
        "status": "pending",
        "score": scored["score"],
        "score_breakdown": scored["breakdown"],
        "message": "",
        "reviewed_at": None,
    })
    return {
        "application_id": app_record["id"],
        "post_id": payload.post_id,
        "status": "applied",
        "created_at": app_record["created_at"],
    }


@router.get("/items/{item_id}/applicants")
def list_applicants(
    item_id: str,
    sort: Literal["score", "created"] = "score",
    current_user: dict = Depends(get_current_user),
):
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.get("provider_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only provider can view applicants")

    apps = applications_store.find_by_field("item_id", item_id)
    if sort == "score":
        apps.sort(key=lambda a: a.get("score", 0), reverse=True)
    else:
        apps.sort(key=lambda a: a.get("created_at", ""), reverse=True)

    enriched = []
    for app in apps:
        creator_info = {}
        for user in users_store.read_all():
            if user.get("id") == app.get("creator_id"):
                creator_info = {
                    "creator_name": user.get("name", ""),
                    "creator_email": user.get("email", ""),
                    "category_tags": user.get("category_tags", []),
                    "personality_tags": user.get("personality_tags", []),
                }
                break

        yt_list = youtube_profiles_store.find_by_field(
            "creator_id",
            app.get("creator_id", ""),
        )
        yt_profile = yt_list[-1] if yt_list else {}
        creator_info["thumbnail_url"] = yt_profile.get("thumbnail_url", "")
        creator_info["subscriber_count"] = yt_profile.get("subscriber_count", 0)
        creator_info["channel_url"] = yt_profile.get("channel_url", "")
        enriched.append({**app, **creator_info})
    return {"applicants": enriched}


@router.patch("/applications/{app_id}")
def review_application(
    app_id: str,
    payload: ReviewRequest,
    current_user: dict = Depends(get_current_user),
):
    from datetime import datetime, UTC
    app_record = applications_store.find_by_id(app_id)
    if app_record is None:
        raise HTTPException(status_code=404, detail="Application not found")
    item = items_store.find_by_id(app_record["item_id"])
    if item is None or item.get("provider_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    updated = applications_store.update(app_id, {
        "status": payload.status,
        "reviewed_at": datetime.now(UTC).isoformat(),
    })
    return {"application": updated}


@router.get("/my/applications")
def my_applications(current_user: dict = Depends(get_current_user)):
    apps = applications_store.find_by_field("creator_id", current_user["id"])
    return {"applications": apps}


@router.get("/applications/me")
def my_applications_for_frontend(
    status: Literal["applied", "in_progress", "completed"] | None = None,
    current_user: dict = Depends(get_current_user),
):
    apps = applications_store.find_by_field("creator_id", current_user["id"])
    performances = JsonlStore("ad_performances").find_by_field(
        "creator_id",
        current_user["id"],
    )
    submitted_app_ids = {p["application_id"] for p in performances}

    results = []
    for app_record in apps:
        status_value = _frontend_status(app_record, submitted_app_ids)
        if status is not None and status_value != status:
            continue
        item = items_store.find_by_id(app_record.get("item_id", ""))
        results.append(_application_response(app_record, item, status_value))

    return {"applications": results}


@router.get("/my/stats")
def my_stats(current_user: dict = Depends(get_current_user)):
    apps = applications_store.find_by_field("creator_id", current_user["id"])
    performances = JsonlStore("ad_performances").find_by_field(
        "creator_id",
        current_user["id"],
    )
    submitted_app_ids = {p["application_id"] for p in performances}
    return {
        "applied": len(apps),
        "approved": sum(1 for a in apps if a.get("status") == "approved"),
        "completed": len(submitted_app_ids),
    }
