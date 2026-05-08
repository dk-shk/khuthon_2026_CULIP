"""
크리에이터 광고 효과 측정 알고리즘.

VIS (Video Impact Score) — 광고 영상 1개당 0~100점
CPS (Creator Portfolio Score) — 크리에이터 종합 등급 분포

핵심 원칙:
1. 조회수 가드레일 — 절대 조회수가 일정 수준 이하면 점수 캡
   (조회수 100에 댓글 50이라도 광고 효과로 인정 X)
2. 광고로서의 실효성 — 단순 참여율이 아니라 실제로 사람에게 닿았는지
3. 댓글 활성도 — 광고 영상은 댓글이 많이 달려야 정말 화제가 된 것
"""

import math


# === 매칭 적합도 (지원 시 자동 계산) — 지역 의존 제거 ===

def calculate_score(creator: dict, item: dict) -> dict:
    """크리에이터-소재 지원 시 자동 매칭 점수"""
    score = 0
    breakdown = {}

    creator_tags = set(creator.get("category_tags", []))
    item_tags = set(item.get("tags", [])) | {item.get("category", "")}
    overlap = len(creator_tags & item_tags)
    cat_score = min(50, overlap * 25)
    breakdown["category_match"] = cat_score
    score += cat_score

    views_score = min(20, int((creator.get("avg_views", 0) / 50000) * 20))
    breakdown["avg_views_norm"] = views_score
    score += views_score

    culture_score = min(15, creator.get("past_culture_content_count", 0) * 2)
    breakdown["culture_experience"] = culture_score
    score += culture_score

    completion_score = int(creator.get("completion_rate", 0) * 15)
    breakdown["completion_rate"] = completion_score
    score += completion_score

    return {"score": score, "breakdown": breakdown}


# === VIS — 영상 1개의 광고 효과 점수 (0~100) ===

MIN_VIEWS_THRESHOLD = 1_000      # 이 미만이면 점수 캡
OPTIMAL_VIEWS = 50_000           # 이 이상이면 도달 점수 만점
HEALTHY_ENGAGEMENT_RATE = 0.06   # 6% — 참여 만점 기준
HEALTHY_COMMENT_RATE = 0.005     # 0.5% — 댓글 활성도 만점 기준


def _format_score(is_shorts: bool, duration: int) -> float:
    if is_shorts:
        return 10.0 if 30 <= duration <= 60 else 6.0
    return 8.0 if duration >= 300 else 4.0


def calculate_vis(performance: dict, subscriber_count: int) -> float:
    """
    Video Impact Score (0~100)

    구성 (조회수 가드레일 통과 시):
      - 도달 점수 (30점): 절대 조회수 로그 스케일
      - 참여 품질 (40점): (좋아요+댓글)/조회수
      - 댓글 활성도 (20점): 댓글/조회수 — 광고는 댓글이 많이 달려야 효과
      - 형식 적합도 (10점): Shorts 30~60초 우대

    가드레일:
      조회수 < 1000 → 점수 비례 캡 (조회수 100에 댓글 50이라도 30점 이상 X)
    """
    views = max(performance.get("view_count", 0), 0)
    likes = performance.get("like_count", 0)
    comments = performance.get("comment_count", 0)
    duration = performance.get("duration_seconds", 0)
    is_shorts = performance.get("is_shorts", False)

    if views < MIN_VIEWS_THRESHOLD:
        # 조회수 부족 — 광고 실효성 없음. 최대 30점 캡.
        cap = (views / MIN_VIEWS_THRESHOLD) * 30 if views > 0 else 0
        return round(cap, 2)

    log_ratio = math.log10(views / MIN_VIEWS_THRESHOLD)
    log_max = math.log10(OPTIMAL_VIEWS / MIN_VIEWS_THRESHOLD)
    reach_score = min(log_ratio / log_max, 1.0) * 30

    eng_rate = (likes + comments) / views
    eng_score = min(eng_rate / HEALTHY_ENGAGEMENT_RATE, 1.0) * 40

    comment_rate = comments / views
    comment_score = min(comment_rate / HEALTHY_COMMENT_RATE, 1.0) * 20

    format_score = _format_score(is_shorts, duration)

    total = reach_score + eng_score + comment_score + format_score
    return round(min(total, 100.0), 2)


# === CPS — 크리에이터 포트폴리오 (광고주가 한눈에 보는 카드) ===

def _vis_tier(score: float) -> str:
    if score >= 90: return "S"
    if score >= 80: return "A"
    if score >= 65: return "B"
    if score >= 50: return "C"
    return "D"


def _overall_rank(tiers: dict) -> str:
    """광고주가 찾고 싶어하는 종합 등급"""
    s, a, b = tiers["S"], tiers["A"], tiers["B"]
    if s >= 2 or (s >= 1 and a >= 2):
        return "탁월"
    if s >= 1 or a >= 2:
        return "우수"
    if a >= 1 or b >= 2:
        return "양호"
    if b >= 1:
        return "보통"
    return "신규"


def _summary_text(tiers: dict, total: int) -> str:
    parts = []
    if tiers["S"] > 0:
        parts.append(f"S급 {tiers['S']}편")
    if tiers["A"] > 0:
        parts.append(f"A급 {tiers['A']}편")
    if not parts and tiers["B"] > 0:
        parts.append(f"B급 {tiers['B']}편")
    if not parts:
        return f"총 {total}편 광고 진행"
    return " · ".join(parts) + " 광고 성과"


def calculate_cps(performances: list[dict], subscriber_count: int, creator: dict) -> dict:
    """
    크리에이터 포트폴리오 (광고주 표시용).

    "S급 2편 · A급 1편 광고 성과" 형태로 한눈에 파악 가능.
    """
    if not performances:
        return {
            "total_ads": 0,
            "tier_distribution": {"S": 0, "A": 0, "B": 0, "C": 0, "D": 0},
            "best_score": 0.0,
            "average_score": 0.0,
            "rank": "신규",
            "summary": "아직 광고 영상이 없습니다",
            "scores": [],
        }

    vis_scores = [calculate_vis(p, subscriber_count) for p in performances]
    tiers = {"S": 0, "A": 0, "B": 0, "C": 0, "D": 0}
    for v in vis_scores:
        tiers[_vis_tier(v)] += 1

    return {
        "total_ads": len(performances),
        "tier_distribution": tiers,
        "best_score": round(max(vis_scores), 1),
        "average_score": round(sum(vis_scores) / len(vis_scores), 1),
        "rank": _overall_rank(tiers),
        "summary": _summary_text(tiers, len(performances)),
        "scores": vis_scores,
    }
