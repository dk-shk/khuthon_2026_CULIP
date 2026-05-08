"""
AI 추천 서비스 (Gemini 기반).

두 방향 매칭:
1. ai_recommend_items — 크리에이터에게 어울리는 소재 추천
2. ai_match_creators_to_item — 광고주에게 어울리는 크리에이터 추천 ⭐ 메인

⚠️ 매칭 원칙 (광고주용):
- 추천 우선순위에 과거 광고 성과(VIS/CPS)는 반영하지 않는다.
- 광고 성과는 광고주가 개별 프로필을 직접 열어서 확인하는 정보다.
- 매칭은 "시청자 인구통계 + 콘텐츠 컨셉" 두 축으로만 평가한다.
  → 신규 크리에이터도 컨셉이 맞으면 동등하게 추천된다.
"""

from app.services.claude_service import call_claude_json


# === 1. 크리에이터 → 소재 추천 ===

ITEM_RECOMMENDATION_PROMPT = """
당신은 전통문화 × 숏폼 크리에이터 매칭 전문가입니다.
크리에이터의 채널 프로필과 문화 소재 후보 목록을 보고 가장 잘 맞는 소재를 추천합니다.

판단 기준:
- 크리에이터 콘텐츠 스타일이 소재의 분위기와 맞는가
- 크리에이터 타겟 시청자가 소재에 관심을 가질 것인가
- 소재의 시각적 매력과 스토리텔링 가능성

반드시 JSON으로만 응답하세요:
{
  "recommendations": [
    {
      "item_id": "소재 id 그대로",
      "match_score": 0부터 100 사이 정수,
      "reason": "추천 이유. 크리에이터에게 직접 말하는 어투로 2문장.",
      "content_hook": "이 소재로 만들 수 있는 숏폼 아이디어 한 줄"
    }
  ]
}
recommendations는 최대 5개, match_score 내림차순 정렬.
item_id는 반드시 입력으로 받은 후보 목록의 id만 사용.
"""


async def ai_recommend_items(
    creator: dict,
    yt_profile: dict,
    candidate_items: list[dict],
) -> list[dict]:
    if not candidate_items:
        return []

    items_summary = "\n".join([
        f"- id:{item['id']} | {item['title']} ({item['category']}) | 태그:{','.join(item.get('tags', []))}"
        for item in candidate_items
    ])

    user_msg = f"""
[크리에이터 프로필]
카테고리 태그: {', '.join(creator.get('category_tags', []))}
콘텐츠 스타일: {yt_profile.get('content_style', '미분석')}
타겟 시청자: {yt_profile.get('target_audience', '미분석')}
채널 강점: {', '.join(yt_profile.get('strengths', []))}
채널 소개: {yt_profile.get('ai_summary', '없음')}

[후보 문화 소재 목록]
{items_summary}
"""
    result = await call_claude_json(ITEM_RECOMMENDATION_PROMPT, user_msg)
    recommendations = result.get("recommendations", [])

    item_map = {item["id"]: item for item in candidate_items}
    recommended_items = [
        {
            **item_map[r["item_id"]],
            "ai_match_score": r["match_score"],
            "ai_reason": r["reason"],
            "ai_content_hook": r["content_hook"],
        }
        for r in recommendations
        if r["item_id"] in item_map
    ]
    return sorted(
        recommended_items,
        key=lambda item: item.get("ai_match_score", 0),
        reverse=True,
    )


# === 2. 광고주 → 크리에이터 추천 ⭐ 메인 ===

CREATOR_MATCHING_PROMPT = """
당신은 전통문화 광고 매칭 전문가입니다.
광고주가 등록한 문화 소재(공고)와 크리에이터 후보 목록을 보고,
이 소재의 컨셉/타겟에 가장 잘 맞는 크리에이터를 추천합니다.

판단 기준 (이 5가지만 사용):
1. 시청자 나이대 — 크리에이터 채널의 주 시청 연령대가 소재 타겟과 맞는가
2. 시청자 성별 — 소재 컨셉이 어필할 성별과 채널 시청자 성별이 맞는가
3. 콘텐츠 유형 (카테고리 태그) — 크리에이터가 다루는 장르가 소재와 어울리는가
4. 채널 강점 — 크리에이터의 강점이 소재 표현에 도움 되는가
5. 콘텐츠 스타일 — 소재의 분위기와 채널 톤앤무드가 맞는가

⚠️ 절대 다음으로 줄세우지 마세요:
- 구독자 수 (1,000명 채널도 컨셉 맞으면 추천)
- 조회수
- 과거 광고 성과 — 신규 크리에이터도 동등하게 평가
- 지역

반드시 JSON으로만 응답하세요:
{
  "recommendations": [
    {
      "creator_id": "크리에이터 id 그대로",
      "match_score": 0부터 100 사이 정수,
      "reason": "왜 이 크리에이터가 이 소재에 어울리는지 2문장. 시청자 나이대/성별/콘텐츠 스타일 중 어떤 점이 맞는지 구체적으로.",
      "expected_outcome": "이 크리에이터가 만들 광고 영상의 예상 강점 한 줄"
    }
  ]
}
recommendations는 최대 5개, match_score 내림차순.
creator_id는 반드시 입력으로 받은 후보 목록의 id만 사용.
"""


async def ai_match_creators_to_item(
    item: dict,
    creator_pool: list[dict],
) -> list[dict]:
    """
    광고주가 등록한 소재(item)에 가장 잘 맞는 크리에이터 추천.

    매칭은 시청자 인구통계 + 콘텐츠 컨셉만 사용.
    포트폴리오는 응답에 포함하지만, AI 매칭 점수에는 영향 없음
    (광고주가 개별 프로필에서 추가 확인하는 정보).

    creator_pool: [
      {
        "creator": {...user fields...},      # category_tags, target_audience_ages 등
        "yt_profile": {...},                  # content_style, strengths
        "portfolio": {...},                   # 표시용 (매칭 가중치 X)
      }
    ]
    """
    if not creator_pool:
        return []

    pool_summary = "\n\n".join([
        f"""- id:{c['creator']['id']}
  채널명: {c['yt_profile'].get('channel_name', c['creator'].get('name', ''))}
  시청자 나이대: {', '.join(c['yt_profile'].get('audience_age_groups', c['creator'].get('target_audience_ages', []))) or '미입력'}
  시청자 성별: {c['yt_profile'].get('audience_gender', c['creator'].get('target_audience_gender')) or '미입력'}
  콘텐츠 유형(카테고리): {', '.join(c['creator'].get('category_tags', []))}
  채널 강점: {', '.join(c['yt_profile'].get('strengths', []))}
  콘텐츠 스타일: {c['yt_profile'].get('content_style', '미분석')}"""
        for c in creator_pool
    ])

    user_msg = f"""
[광고할 문화 소재]
제목: {item.get('title')}
카테고리: {item.get('category')}
설명: {item.get('description', '')[:300]}
태그: {', '.join(item.get('tags', []))}

[크리에이터 후보 풀]
{pool_summary}
"""
    result = await call_claude_json(CREATOR_MATCHING_PROMPT, user_msg)
    recommendations = result.get("recommendations", [])

    pool_map = {c["creator"]["id"]: c for c in creator_pool}
    matches = [
        {
            "creator_id": r["creator_id"],
            "name": pool_map[r["creator_id"]]["creator"].get("name", ""),
            "channel_name": pool_map[r["creator_id"]]["yt_profile"].get("channel_name", ""),
            "channel_url": pool_map[r["creator_id"]]["yt_profile"].get("channel_url", ""),
            "thumbnail_url": pool_map[r["creator_id"]]["yt_profile"].get("thumbnail_url", ""),
            "subscriber_count": pool_map[r["creator_id"]]["yt_profile"].get("subscriber_count", 0),
            "target_audience_ages": pool_map[r["creator_id"]]["creator"].get("target_audience_ages", []),
            "target_audience_gender": pool_map[r["creator_id"]]["creator"].get("target_audience_gender"),
            "category_tags": pool_map[r["creator_id"]]["creator"].get("category_tags", []),
            # 포트폴리오는 표시만 — 광고주가 프로필 클릭해서 보는 정보
            "portfolio": pool_map[r["creator_id"]]["portfolio"],
            "ai_match_score": r["match_score"],
            "ai_reason": r["reason"],
            "expected_outcome": r["expected_outcome"],
        }
        for r in recommendations
        if r["creator_id"] in pool_map
    ]
    return sorted(
        matches,
        key=lambda match: match.get("ai_match_score", 0),
        reverse=True,
    )
