from app.services.claude_service import call_claude_json

ANALYSIS_PROMPT = """
당신은 유튜브 크리에이터 분석가입니다.
채널 정보와 최근 영상 목록을 보고 이 크리에이터의 특징을 분석하세요.

반드시 JSON으로만 응답:
{
  "category_tags": ["태그1", "태그2", "태그3"],
  "content_style": "콘텐츠 스타일 한 줄 요약",
  "target_audience": "주 타겟 시청자층",
  "shorts_ratio": 0.0~1.0,
  "upload_frequency_per_week": 숫자,
  "avg_engagement_rate": 0.0~1.0,
  "strengths": ["강점1", "강점2"],
  "ai_summary": "광고주를 위한 크리에이터 종합 소개 2-3문장"
}
"""


async def analyze_creator(channel_info: dict, recent_videos: list[dict]) -> dict:
    video_summary = "\n".join([
        f"- {v['title']} (조회수:{v['view_count']}, 좋아요:{v['like_count']}, 길이:{v['duration_seconds']}초)"
        for v in recent_videos[:10]
    ])
    user_msg = f"""
채널명: {channel_info['title']}
구독자: {channel_info['subscriber_count']}
총 영상 수: {channel_info['video_count']}
채널 소개: {channel_info['description'][:200]}

최근 영상 목록:
{video_summary}
"""
    return await call_claude_json(ANALYSIS_PROMPT, user_msg)
