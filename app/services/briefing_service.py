from app.services.claude_service import call_claude_json

BRIEFING_SYSTEM_PROMPT = """
당신은 한국 전통문화 전문가이자 크리에이터 브리핑 작성자입니다.
소재 제공자가 등록한 문화 소재 정보를 바탕으로,
숏폼 크리에이터가 바로 활용할 수 있는 '문화 브리핑'을 작성합니다.

반드시 아래 섹션을 포함하세요:
1. core_context: 이 전통이 왜 중요한지, 역사적 배경 (3-5문장)
2. characters: 주요 요소별 설명과 숨겨진 의미
3. cautions: 흔히 틀리는 사실들 (잘못된 정보 → 올바른 정보 형식으로)
4. connected_stories: 흥미로운 에피소드, 인물, 역사적 사건
5. nearby: 함께 다룰 수 있는 주변 장소/음식/체험

톤: 학술적이지 않게, 20대 크리에이터가 읽기 편한 말투로.
반드시 JSON 형식으로만 응답하세요:
{"core_context": "...", "characters": "...", "cautions": "...", "connected_stories": "...", "nearby": "..."}
"""


async def generate_briefing(item: dict) -> dict:
    user_msg = (
        f"소재명: {item['title']}\n"
        f"카테고리: {item['category']}\n"
        f"지역: {item['region']}\n"
        f"설명: {item['description']}\n"
        f"태그: {', '.join(item.get('tags', []))}\n"
        f"참고 사실:\n" + "\n".join(f"- {f}" for f in item.get("reference_facts", []))
    )
    sections = await call_claude_json(BRIEFING_SYSTEM_PROMPT, user_msg)
    return {
        "item_id": item["id"],
        "sections": sections,
        "content": "\n\n".join(f"## {k}\n{v}" for k, v in sections.items()),
        "model": "gemini-2.5-flash",
    }
