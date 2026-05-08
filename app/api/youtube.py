from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.api.auth import get_current_user
from app.core.storage import JsonlStore
from app.services.youtube_service import get_channel_info, get_recent_videos
from app.services.creator_analysis_service import analyze_creator

router = APIRouter(prefix="/youtube", tags=["youtube"])
youtube_profiles_store = JsonlStore("youtube_profiles")


class ChannelConnectRequest(BaseModel):
    channel_url: str = Field(min_length=1)
    access_token: str | None = None  # Google OAuth access_token (yt-analytics.readonly scope)


@router.post("/connect")
async def connect_channel(
    payload: ChannelConnectRequest,
    current_user: dict = Depends(get_current_user),
):
    from app.services.youtube_service import get_audience_demographics

    channel_info = await get_channel_info(payload.channel_url)
    if channel_info is None:
        raise HTTPException(status_code=404, detail="채널을 찾을 수 없습니다")

    recent_videos = await get_recent_videos(channel_info["uploads_playlist_id"])
    analysis = await analyze_creator(channel_info, recent_videos)

    # YouTube Analytics API로 시청자 인구통계 수집 (access_token 있을 때만)
    demographics = {}
    if payload.access_token:
        demographics = await get_audience_demographics(payload.access_token)

    existing = youtube_profiles_store.find_by_field("creator_id", current_user["id"])
    profile_data = {
        "creator_id": current_user["id"],
        "channel_id": channel_info["channel_id"],
        "channel_url": payload.channel_url,
        "channel_name": channel_info["title"],
        "thumbnail_url": channel_info.get("thumbnail_url", ""),
        "subscriber_count": channel_info["subscriber_count"],
        "video_count": channel_info["video_count"],
        **analysis,
        **demographics,  # audience_age_groups, audience_gender
    }

    if existing:
        profile = youtube_profiles_store.update(existing[-1]["id"], profile_data)
    else:
        profile = youtube_profiles_store.append(profile_data)

    return {"profile": profile}


@router.get("/profile/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    profiles = youtube_profiles_store.find_by_field("creator_id", current_user["id"])
    if not profiles:
        raise HTTPException(status_code=404, detail="YouTube 프로필 없음")
    return {"profile": profiles[-1]}


@router.get("/profile/{creator_id}")
def get_profile(creator_id: str):
    profiles = youtube_profiles_store.find_by_field("creator_id", creator_id)
    if not profiles:
        raise HTTPException(status_code=404, detail="YouTube 프로필 없음")
    return {"profile": profiles[-1]}
