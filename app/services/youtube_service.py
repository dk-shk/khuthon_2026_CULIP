import re
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

import httpx

from app.core.config import settings

YOUTUBE_API_BASE = "https://www.googleapis.com/youtube/v3"
YOUTUBE_ANALYTICS_BASE = "https://youtubeanalytics.googleapis.com/v2"


def _require_api_key() -> str:
    if not settings.YOUTUBE_API_KEY:
        raise ValueError("YOUTUBE_API_KEY is not configured")
    return settings.YOUTUBE_API_KEY


def _parse_duration_seconds(duration: str) -> int:
    match = re.fullmatch(
        r"P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?",
        duration,
    )
    if match is None:
        return 0
    parts = {key: int(value or 0) for key, value in match.groupdict().items()}
    return (
        parts["days"] * 86400
        + parts["hours"] * 3600
        + parts["minutes"] * 60
        + parts["seconds"]
    )


def _extract_channel_lookup(channel_url: str) -> tuple[str, str] | None:
    value = channel_url.strip()
    if value.startswith("UC") and len(value) >= 20:
        return ("id", value)
    if value.startswith("@"):
        return ("handle", value)

    parsed = urlparse(value)
    path_parts = [part for part in parsed.path.split("/") if part]
    if not path_parts:
        return None
    if path_parts[0] == "channel" and len(path_parts) > 1:
        return ("id", path_parts[1])
    if path_parts[0].startswith("@"):
        return ("handle", path_parts[0])
    if path_parts[0] == "user" and len(path_parts) > 1:
        return ("username", path_parts[1])
    if path_parts[0] == "c" and len(path_parts) > 1:
        return ("search", path_parts[1])
    return ("search", path_parts[-1])


def _extract_video_id(video_url: str) -> str | None:
    value = video_url.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value

    parsed = urlparse(value)
    if parsed.netloc.endswith("youtu.be"):
        return parsed.path.strip("/") or None
    query_video_id = parse_qs(parsed.query).get("v")
    if query_video_id:
        return query_video_id[0]
    path_parts = [part for part in parsed.path.split("/") if part]
    for marker in ("shorts", "embed", "live"):
        if marker in path_parts:
            index = path_parts.index(marker)
            if len(path_parts) > index + 1:
                return path_parts[index + 1]
    return None


async def get_channel_info(channel_url: str) -> dict | None:
    lookup = _extract_channel_lookup(channel_url)
    if lookup is None:
        return None

    lookup_type, lookup_value = lookup
    params = {
        "part": "snippet,statistics,contentDetails",
        "key": _require_api_key(),
    }
    if lookup_type == "id":
        params["id"] = lookup_value
    elif lookup_type == "handle":
        params["forHandle"] = lookup_value
    elif lookup_type == "username":
        params["forUsername"] = lookup_value
    else:
        params["q"] = lookup_value
        params["type"] = "channel"
        params["maxResults"] = 1
        async with httpx.AsyncClient(timeout=20.0) as client:
            search_response = await client.get(f"{YOUTUBE_API_BASE}/search", params=params)
            search_response.raise_for_status()
            search_items = search_response.json().get("items", [])
        if not search_items:
            return None
        channel_id = search_items[0].get("id", {}).get("channelId")
        if not channel_id:
            return None
        params = {
            "part": "snippet,statistics,contentDetails",
            "id": channel_id,
            "key": _require_api_key(),
        }

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(f"{YOUTUBE_API_BASE}/channels", params=params)
        response.raise_for_status()
        items = response.json().get("items", [])

    if not items:
        return None

    channel = items[0]
    snippet = channel.get("snippet", {})
    statistics = channel.get("statistics", {})
    uploads = (
        channel.get("contentDetails", {})
        .get("relatedPlaylists", {})
        .get("uploads", "")
    )
    thumbnails = snippet.get("thumbnails", {})
    thumbnail = thumbnails.get("high") or thumbnails.get("medium") or thumbnails.get("default") or {}

    return {
        "channel_id": channel.get("id", ""),
        "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
        "thumbnail_url": thumbnail.get("url", ""),
        "subscriber_count": int(statistics.get("subscriberCount") or 0),
        "video_count": int(statistics.get("videoCount") or 0),
        "view_count": int(statistics.get("viewCount") or 0),
        "uploads_playlist_id": uploads,
    }


async def get_recent_videos(uploads_playlist_id: str) -> list[dict]:
    if not uploads_playlist_id:
        return []

    async with httpx.AsyncClient(timeout=20.0) as client:
        playlist_response = await client.get(
            f"{YOUTUBE_API_BASE}/playlistItems",
            params={
                "part": "snippet,contentDetails",
                "playlistId": uploads_playlist_id,
                "maxResults": 10,
                "key": _require_api_key(),
            },
        )
        playlist_response.raise_for_status()
        playlist_items = playlist_response.json().get("items", [])

        video_ids = [
            item.get("contentDetails", {}).get("videoId")
            for item in playlist_items
            if item.get("contentDetails", {}).get("videoId")
        ]
        if not video_ids:
            return []

        videos_response = await client.get(
            f"{YOUTUBE_API_BASE}/videos",
            params={
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(video_ids),
                "key": _require_api_key(),
            },
        )
        videos_response.raise_for_status()
        videos = videos_response.json().get("items", [])

    return [_normalize_video(video) for video in videos]


async def get_video_info(video_url: str) -> dict | None:
    video_id = _extract_video_id(video_url)
    if video_id is None:
        return None

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{YOUTUBE_API_BASE}/videos",
            params={
                "part": "snippet,statistics,contentDetails",
                "id": video_id,
                "key": _require_api_key(),
            },
        )
        response.raise_for_status()
        videos = response.json().get("items", [])

    if not videos:
        return None
    return _normalize_video(videos[0])


async def get_audience_demographics(access_token: str) -> dict:
    """
    YouTube Analytics API로 시청자 나이대/성별 분포 수집.
    access_token: Google OAuth 토큰 (scope: yt-analytics.readonly)

    반환:
    {
      "audience_age_groups": ["20대", "30대"],   # 비율 상위 2개
      "audience_gender": "여성 위주",             # 남성/여성/혼성
      "audience_demographics_raw": {...},         # 원본 데이터
      "total_watch_hours": 8.4                    # 최근 90일 총 시청 지속 시간
    }
    """
    end_date = date.today().isoformat()
    start_date = (date.today() - timedelta(days=90)).isoformat()

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                f"{YOUTUBE_ANALYTICS_BASE}/reports",
                params={
                    "ids": "channel==MINE",
                    "metrics": "viewerPercentage",
                    "dimensions": "ageGroup,gender",
                    "startDate": start_date,
                    "endDate": end_date,
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            data = response.json()

            watch_response = await client.get(
                f"{YOUTUBE_ANALYTICS_BASE}/reports",
                params={
                    "ids": "channel==MINE",
                    "metrics": "estimatedMinutesWatched",
                    "startDate": start_date,
                    "endDate": end_date,
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            watch_response.raise_for_status()
            watch_data = watch_response.json()
    except Exception:
        return {}

    rows = data.get("rows", [])
    if not rows:
        return {}

    # ageGroup 값: "age13-17", "age18-24", "age25-34", "age35-44", "age45-54", "age55-64", "age65-"
    age_label_map = {
        "age13-17": "10대", "age18-24": "20대", "age25-34": "20대",
        "age35-44": "30대", "age45-54": "40대", "age55-64": "50대 이상", "age65-": "50대 이상",
    }

    age_totals: dict[str, float] = {}
    gender_totals: dict[str, float] = {"male": 0.0, "female": 0.0}

    for row in rows:
        age_group, gender, percentage = row[0], row[1], float(row[2])
        label = age_label_map.get(age_group, age_group)
        age_totals[label] = age_totals.get(label, 0.0) + percentage
        if gender in gender_totals:
            gender_totals[gender] += percentage

    top_ages = sorted(age_totals, key=lambda k: age_totals[k], reverse=True)[:2]

    male_pct = gender_totals["male"]
    female_pct = gender_totals["female"]
    if male_pct > female_pct * 1.3:
        gender_label = "남성 위주"
    elif female_pct > male_pct * 1.3:
        gender_label = "여성 위주"
    else:
        gender_label = "혼성"

    return {
        "audience_age_groups": top_ages,
        "audience_gender": gender_label,
        "audience_demographics_raw": age_totals,
        "total_watch_hours": round((watch_data.get("rows", [[0]])[0][0] or 0) / 60, 1),
    }


def _normalize_video(video: dict) -> dict:
    snippet = video.get("snippet", {})
    statistics = video.get("statistics", {})
    content_details = video.get("contentDetails", {})
    return {
        "video_id": video.get("id", ""),
        "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
        "published_at": snippet.get("publishedAt", ""),
        "thumbnail_url": (
            snippet.get("thumbnails", {}).get("high")
            or snippet.get("thumbnails", {}).get("medium")
            or snippet.get("thumbnails", {}).get("default")
            or {}
        ).get("url", ""),
        "view_count": int(statistics.get("viewCount", 0)),
        "like_count": int(statistics.get("likeCount", 0)),
        "comment_count": int(statistics.get("commentCount", 0)),
        "tags": snippet.get("tags", []),
        "duration_seconds": _parse_duration_seconds(content_details.get("duration", "")),
    }
