from fastapi import APIRouter

router = APIRouter(prefix="/tags", tags=["tags"])

CATEGORY_TAGS = [
    "게임", "메이크업", "힐링", "브이로그", "소통",
    "요리", "먹방", "베이킹", "뉴스", "음악",
    "여행", "키즈", "리뷰", "교육/지식", "DIY", "운동", "자기계발",
]

PERSONALITY_TAGS = [
    "친근한", "진정성 있는", "스토리텔링", "공감능력",
    "꾸준한", "실행력 있는", "추진력", "편집을 잘하는",
    "차별화", "트렌디한", "전문성 있는", "팬층이 탄탄한",
    "비주얼적인", "독특한 아이디어",
]

CONTENT_STYLE_TAGS = [
    "자막 중심", "TTS", "더빙", "다이나믹", "정갈한",
    "차분한", "하이 텐션", "병맛", "직설적인", "실험적인",
    "튜토리얼성", "정보전달", "관찰형", "미스터리",
    "고퀄리티", "유머스러운", "MBTI T", "MBTI F", "소통이 활발한",
]


@router.get("")
def get_tags():
    return {
        "category_tags": CATEGORY_TAGS,
        "personality_tags": PERSONALITY_TAGS,
        "content_style_tags": CONTENT_STYLE_TAGS,
    }
