from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.api.auth import get_current_user
from app.core.storage import JsonlStore
from app.services.youtube_service import get_video_info

router = APIRouter(prefix="/ad-performance", tags=["ad_performance"])
performances_store = JsonlStore("ad_performances")
applications_store = JsonlStore("applications")
items_store = JsonlStore("cultural_items")


class PerformanceSubmit(BaseModel):
    application_id: str
    video_url: str = Field(min_length=1)


@router.post("")
async def submit_performance(
    payload: PerformanceSubmit,
    current_user: dict = Depends(get_current_user),
):
    app_record = applications_store.find_by_id(payload.application_id)
    if app_record is None:
        raise HTTPException(status_code=404, detail="지원 내역 없음")
    if app_record.get("creator_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="본인 지원만 등록 가능")

    video_info = await get_video_info(payload.video_url)
    if video_info is None:
        raise HTTPException(status_code=404, detail="영상을 찾을 수 없습니다")

    engagement_rate = 0.0
    if video_info["view_count"] > 0:
        engagement_rate = round(
            (video_info["like_count"] + video_info["comment_count"])
            / video_info["view_count"], 4
        )

    record = performances_store.append({
        "application_id": payload.application_id,
        "item_id": app_record["item_id"],
        "creator_id": current_user["id"],
        "provider_id": (items_store.find_by_id(app_record["item_id"]) or {}).get("provider_id"),
        "video_url": payload.video_url,
        **video_info,
        "engagement_rate": engagement_rate,
        "is_shorts": video_info["duration_seconds"] <= 60,
    })
    return {"performance": record}


@router.get("/my")
def my_portfolio(current_user: dict = Depends(get_current_user)):
    records = performances_store.find_by_field("creator_id", current_user["id"])
    return {"portfolio": records}


@router.get("/provider")
def provider_dashboard(current_user: dict = Depends(get_current_user)):
    records = performances_store.find_by_field("provider_id", current_user["id"])
    total = len(records)
    avg_engagement = (
        sum(r.get("engagement_rate", 0) for r in records) / total
        if total else 0
    )
    return {
        "total_ads": total,
        "avg_engagement_rate": round(avg_engagement, 4),
        "performances": records,
    }
