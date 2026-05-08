from app.services.claude_service import call_claude_json

FACTCHECK_SYSTEM_PROMPT = """
당신은 한국 전통문화 팩트체커입니다.
크리에이터가 작성한 대본/자막 텍스트를 검토하여 문화적 오류를 찾아냅니다.
아래 '기준 사실'을 참고하여 텍스트의 정확성을 검증하세요.

반드시 JSON으로만 응답하세요:
{
  "issues_count": 정수,
  "issues": [
    {
      "original": "문제가 있는 원문 부분",
      "correction": "올바른 정보와 설명",
      "severity": "high | medium | low"
    }
  ],
  "passed_facts": ["정확한 부분 목록"]
}

severity: high=역사적 시대/기원/지정등급 오류, medium=용도/맥락/의미 오류, low=미세한 뉘앙스 차이
"""


async def check_facts(item: dict, creator_text: str) -> dict:
    user_msg = (
        f"[기준 사실 - {item['title']}]\n"
        + "\n".join(f"- {f}" for f in item.get("reference_facts", []))
        + f"\n\n[크리에이터 텍스트]\n{creator_text}"
    )
    return await call_claude_json(FACTCHECK_SYSTEM_PROMPT, user_msg)
