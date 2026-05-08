from fastapi import APIRouter, Depends, HTTPException
from app.api.auth import get_current_user
from app.core.storage import JsonlStore
from app.services.scoring_service import _vis_tier, calculate_cps, calculate_vis
from app.services.recommendation_service import ai_match_creators_to_item

router = APIRouter(prefix="/creators", tags=["creators"])
users_store = JsonlStore("users")
youtube_profiles_store = JsonlStore("youtube_profiles")
performances_store = JsonlStore("ad_performances")
items_store = JsonlStore("cultural_items")


def _build_portfolio(creator: dict) -> tuple[dict, dict, int]:
    """크리에이터의 (포트폴리오, yt_profile, subscriber_count) 계산"""
    performances = performances_store.find_by_field("creator_id", creator["id"])
    yt_profiles = youtube_profiles_store.find_by_field("creator_id", creator["id"])
    yt_profile = yt_profiles[-1] if yt_profiles else {}
    subscriber_count = yt_profile.get("subscriber_count") or creator.get("follower_count", 0)
    portfolio = calculate_cps(performances, subscriber_count, creator)
    return portfolio, yt_profile, subscriber_count


@router.get("")
def list_creators(
    category: str | None = None,
    min_subscribers: int | None = None,
    current_user: dict = Depends(get_current_user),
):
    """광고주용 크리에이터 목록 — 정렬은 등록 순, 포트폴리오는 표시 정보"""
    creators = [u for u in users_store.read_all() if u.get("role") == "creator"]
    yt_profiles = {p["creator_id"]: p for p in youtube_profiles_store.read_all()}

    result = []
    for creator in creators:
        yt = yt_profiles.get(creator["id"], {})
        portfolio, _, _ = _build_portfolio(creator)
        merged = {
            "id": creator["id"],
            "name": creator["name"],
            "category_tags": yt.get("category_tags", creator.get("category_tags", [])),
            "subscriber_count": yt.get("subscriber_count", creator.get("follower_count", 0)),
            "avg_engagement_rate": yt.get("avg_engagement_rate", 0),
            "content_style": yt.get("content_style", ""),
            "ai_summary": yt.get("ai_summary", ""),
            "shorts_ratio": yt.get("shorts_ratio", 0),
            "channel_url": yt.get("channel_url", ""),
            "thumbnail_url": yt.get("thumbnail_url", ""),
            "portfolio_rank": portfolio["rank"],
            "portfolio_summary": portfolio["summary"],
            "tier_distribution": portfolio["tier_distribution"],
        }
        if category and category not in merged["category_tags"]:
            continue
        if min_subscribers and merged["subscriber_count"] < min_subscribers:
            continue
        result.append(merged)

    # 포트폴리오 등급으로 정렬하지 않는다. 광고주는 개별 프로필에서 포트폴리오를 확인한다.
    return {"creators": result}


@router.get("/{creator_id}/portfolio")
def creator_portfolio(creator_id: str):
    """크리에이터 개인 포트폴리오 — VIS/CPS 등급 분포"""
    creator = users_store.find_by_id(creator_id)
    if creator is None:
        raise HTTPException(status_code=404, detail="크리에이터를 찾을 수 없습니다")

    performances = performances_store.find_by_field("creator_id", creator_id)
    portfolio, yt_profile, subscriber_count = _build_portfolio(creator)

    return {
        "creator": {
            "id": creator["id"],
            "name": creator.get("name"),
            "category_tags": creator.get("category_tags", []),
        },
        "youtube_profile": yt_profile or None,
        "portfolio": portfolio,
        "ad_history": [
            {
                **p,
                "vis": (vis := calculate_vis(p, subscriber_count)),
                "vis_grade": _vis_tier(vis),
            }
            for p in performances
        ],
    }


@router.post("/match-for-item/{item_id}")
async def match_creators_for_item(
    item_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    광고주용 — 특정 소재에 가장 잘 맞는 크리에이터 AI 추천 ⭐ 메인 기능

    필터링 (1단계):
      - 유튜브 프로필이 있는 크리에이터만

    AI 매칭 (2단계, Gemini):
      - 컨셉/시청자 기반 매칭
      - 구독자 수/지역/포트폴리오 등급으로 줄세우지 않음
    """
    item = items_store.find_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="소재를 찾을 수 없습니다")
    if item.get("provider_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="본인이 등록한 소재만 매칭 요청 가능합니다")

    # 후보 풀 구성 — 유튜브 프로필이 있는 모든 크리에이터.
    # ⚠️ 광고 성과(rank)로 풀을 거르지 않음. 신규 크리에이터도 동등하게 후보.
    # 포트폴리오 정보는 응답에만 포함해서 광고주가 프로필에서 확인할 수 있게 함.
    creators = [u for u in users_store.read_all() if u.get("role") == "creator"]
    pool = []
    for creator in creators:
        portfolio, yt_profile, _ = _build_portfolio(creator)
        if not yt_profile:
            continue
        pool.append({
            "creator": creator,
            "yt_profile": yt_profile,
            "portfolio": portfolio,
        })

    if not pool:
        return {"matches": [], "message": "유튜브 채널이 연동된 크리에이터가 없습니다"}

    # Gemini 입력 토큰 제한을 위해 최대 20명까지만 전달 (정렬 안 함, 등록 순 그대로)
    candidate_pool = pool[:20]

    # 2단계: AI 매칭 (Gemini)
    try:
        matches = await ai_match_creators_to_item(item, candidate_pool)
        matches.sort(key=lambda match: match.get("ai_match_score", 0), reverse=True)
    except Exception:
        # AI 실패 시 정렬 없이 후보 풀 상위 5명으로 폴백
        matches = [
            {
                "creator_id": c["creator"]["id"],
                "name": c["creator"].get("name", ""),
                "channel_name": c["yt_profile"].get("channel_name", ""),
                "channel_url": c["yt_profile"].get("channel_url", ""),
                "thumbnail_url": c["yt_profile"].get("thumbnail_url", ""),
                "subscriber_count": c["yt_profile"].get("subscriber_count", 0),
                "portfolio": c["portfolio"],
                "ai_match_score": 0,
                "ai_reason": "AI 분석 일시 불가 — 등록 순 후보 추천",
                "expected_outcome": "",
            }
            for c in candidate_pool[:5]
        ]

    return {"matches": matches, "item": {"id": item["id"], "title": item.get("title")}}
