import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

DATA_DIR = Path("data")


def now() -> str:
    return datetime.now(UTC).isoformat()


def write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


def make_user(email: str, name: str, role: str, **extra) -> dict:
    return {
        "id": str(uuid4()),
        "email": email,
        "name": name,
        "role": role,
        "created_at": now(),
        "hashed_password": None,
        **extra,
    }


def build_creators() -> list[dict]:
    regions = [
        "서울",
        "서울",
        "서울",
        "서울",
        "서울",
        "경북",
        "경북",
        "경북",
        "전남",
        "전남",
        "부산",
        "부산",
        "제주",
        "충남",
        "강원",
    ]
    tag_choices = [
        ["먹방"],
        ["교육", "역사"],
        ["브이로그"],
        ["ASMR"],
        ["여행"],
        ["뷰티"],
        ["음악"],
    ]
    audience_age_choices = [
        ["20대", "30대"],
        ["20대", "30대", "40대"],
        ["20대"],
        ["20대", "30대"],
        ["30대", "40대"],
        ["10대", "20대"],
        ["30대", "40대", "50대 이상"],
    ]
    audience_gender_choices = [
        "여성 위주", "혼성", "여성 위주", "여성 위주", "혼성", "여성 위주", "혼성",
    ]
    platforms = ["youtube_shorts", "tiktok", "instagram_reels"]
    followers = [
        1000,
        3500,
        8000,
        12000,
        22000,
        41000,
        65000,
        90000,
        125000,
        160000,
        210000,
        260000,
        330000,
        410000,
        500000,
    ]

    creators = []
    for index, region in enumerate(regions):
        follower_count = followers[index]
        avg_views = int(follower_count * (0.05 + (index % 4) * 0.05))
        creators.append(
            make_user(
                email=f"creator{index + 1:02d}@example.com",
                name=f"힙트 크리에이터 {index + 1}",
                role="creator",
                category_tags=tag_choices[index % len(tag_choices)],
                target_audience_ages=audience_age_choices[index % len(audience_age_choices)],
                target_audience_gender=audience_gender_choices[index % len(audience_gender_choices)],
                region=region,
                follower_count=follower_count,
                avg_views=avg_views,
                past_culture_content_count=index % 16,
                completion_rate=round(0.5 + (index % 6) * 0.1, 2),
                platform=platforms[index % len(platforms)],
            )
        )
    return creators


def build_items(provider_id: str) -> list[dict]:
    rows = [
        (
            "안동 하회탈",
            "공예",
            "경북",
            ["탈", "안동", "국보", "풍자", "탈놀이"],
            [
                "고려시대 12세기경 제작으로 추정된다.",
                "오리나무로 제작된 목조 탈이다.",
                "하회별신굿탈놀이에서 사용되었다.",
                "양반탈은 턱이 분리되어 말하는 듯한 표정을 만든다.",
                "국보 제121호로 지정되어 있다.",
            ],
            ["하회마을", "병산서원", "안동 찜닭골목"],
        ),
        (
            "종묘제례악",
            "음악",
            "서울",
            ["종묘", "제례", "유네스코", "조선"],
            [
                "조선 왕실의 제례에서 연주된 음악과 춤이다.",
                "종묘대제와 함께 전승된다.",
                "유네스코 인류무형문화유산에 등재되었다.",
                "보태평과 정대업 음악을 중심으로 구성된다.",
            ],
            ["종묘", "창덕궁", "익선동"],
        ),
        (
            "나전칠기",
            "공예",
            "전남",
            ["옻칠", "자개", "공예", "통영"],
            [
                "자개를 붙이고 옻칠로 마감하는 전통 공예다.",
                "고려시대부터 뛰어난 기술로 알려졌다.",
                "빛의 각도에 따라 자개의 색이 달라진다.",
                "생활용품과 장식품에 모두 활용되었다.",
            ],
            ["공예 공방", "전통시장"],
        ),
        (
            "제주 해녀 물질",
            "의례",
            "제주",
            ["해녀", "제주", "유네스코", "잠수"],
            [
                "해녀는 산소 장비 없이 바다에서 해산물을 채취한다.",
                "공동체 문화와 지식이 함께 전승된다.",
                "유네스코 인류무형문화유산에 등재되었다.",
                "숨비소리는 물질 후 내는 독특한 호흡 소리다.",
            ],
            ["해녀박물관", "성산일출봉", "제주 전통시장"],
        ),
        (
            "강강술래",
            "무용",
            "전남",
            ["강강술래", "추석", "원무", "유네스코"],
            [
                "여성들이 손을 잡고 원을 그리며 노래하고 춤춘다.",
                "추석 무렵 남해안 지역에서 활발히 전승되었다.",
                "유네스코 인류무형문화유산에 등재되었다.",
                "놀이와 의례, 공동체성이 결합된 전통이다.",
            ],
            ["진도", "해남", "남도 음식거리"],
        ),
        (
            "한산모시짜기",
            "공예",
            "충남",
            ["모시", "한산", "직물", "유네스코"],
            [
                "충남 서천 한산 지역의 모시 직조 기술이다.",
                "모시는 여름 옷감으로 통기성이 뛰어나다.",
                "유네스코 인류무형문화유산에 등재되었다.",
                "재배부터 짜기까지 여러 공정이 필요하다.",
            ],
            ["한산모시관", "서천 시장"],
        ),
        (
            "안동 찜닭",
            "음식",
            "경북",
            ["찜닭", "안동", "닭", "간장"],
            [
                "안동 구시장 일대에서 대중화된 음식이다.",
                "간장 양념과 당면, 채소를 함께 조린다.",
                "지역 음식 관광 소재로 널리 알려져 있다.",
            ],
            ["안동구시장", "하회마을", "월영교"],
        ),
        (
            "경복궁 수문장 교대의식",
            "의례",
            "서울",
            ["경복궁", "수문장", "교대", "조선"],
            [
                "조선시대 궁궐 호위 문화를 재현한 의식이다.",
                "수문장은 궁궐 문을 지키는 책임자였다.",
                "현재 경복궁 관광 프로그램으로 운영된다.",
                "복식과 군례 절차를 볼 수 있다.",
            ],
            ["경복궁", "광화문", "국립민속박물관"],
        ),
        (
            "판소리",
            "공연",
            "전남",
            ["판소리", "소리꾼", "고수", "유네스코"],
            [
                "소리꾼과 고수가 함께 긴 이야기를 음악으로 풀어낸다.",
                "창, 아니리, 발림으로 구성된다.",
                "춘향가, 심청가 등 다섯 마당이 대표적이다.",
                "유네스코 인류무형문화유산에 등재되었다.",
                "관객의 추임새가 공연의 일부가 된다.",
            ],
            ["국립창극단", "남도소리울림터"],
        ),
        (
            "봉산탈춤",
            "공연",
            "서울",
            ["탈춤", "봉산", "황해도", "무형문화재"],
            [
                "황해도 봉산 지역에서 전승된 탈놀이다.",
                "양반 풍자와 서민적 해학이 두드러진다.",
                "국가무형문화재로 지정되어 전승된다.",
                "현재는 서울 등지에서도 보존회 중심으로 공연된다.",
            ],
            ["남산골한옥마을", "전통공연장"],
        ),
    ]

    items = []
    for title, category, region, tags, facts, nearby in rows:
        items.append(
            {
                "id": str(uuid4()),
                "provider_id": provider_id,
                "title": title,
                "category": category,
                "region": region,
                "description": f"{title}은(는) {region} 지역과 연결된 대표 전통문화 소재입니다.",
                "tags": tags,
                "reference_facts": facts,
                "nearby_spots": nearby,
                "content_count": 0,
                "created_at": now(),
                "status": "active",
            }
        )
    return items


def build_youtube_profiles(creators: list[dict]) -> list[dict]:
    styles = [
        # (강점, 콘텐츠 스타일, 카테고리, shorts_ratio, 나이대, 성별)
        ("먹방 전문 크리에이터로 전통 음식 콘텐츠에 강점", "먹방/음식", ["먹방", "음식"], 0.8, ["20대", "30대"], "여성 위주"),
        ("역사 교육 채널로 전통문화 설명에 특화", "교육/역사", ["교육", "역사"], 0.3, ["20대", "30대", "40대"], "혼성"),
        ("일상 브이로그로 지역 문화 소개", "브이로그/여행", ["브이로그"], 0.6, ["20대"], "여성 위주"),
        ("ASMR 콘텐츠로 전통 공예 과정 영상 제작", "ASMR/공예", ["ASMR"], 0.5, ["20대", "30대"], "여성 위주"),
        ("여행 채널로 지역 전통문화 탐방", "여행/문화", ["여행"], 0.7, ["30대", "40대"], "혼성"),
        ("뷰티 크리에이터로 전통 복식 콘텐츠 시도", "뷰티/패션", ["뷰티"], 0.4, ["10대", "20대"], "여성 위주"),
        ("국악/전통음악 전문 채널", "음악/공연", ["음악"], 0.2, ["30대", "40대", "50대 이상"], "혼성"),
    ]
    profiles = []
    for i, creator in enumerate(creators):
        style_data = styles[i % len(styles)]
        follower = creator["follower_count"]
        profiles.append({
            "id": str(uuid4()),
            "created_at": now(),
            "creator_id": creator["id"],
            "channel_id": f"UC{uuid4().hex[:22]}",
            "channel_url": f"https://youtube.com/@hiptrad_creator{i+1:02d}",
            "channel_name": creator["name"],
            "thumbnail_url": "",
            "subscriber_count": follower,
            "video_count": 30 + (i * 7),
            "view_count": follower * 80,
            "category_tags": style_data[2],
            "content_style": style_data[1],
            "target_audience": "20-30대 전통문화 관심층",
            "audience_age_groups": style_data[4],
            "audience_gender": style_data[5],
            "shorts_ratio": style_data[3],
            "upload_frequency_per_week": round(0.5 + (i % 5) * 0.5, 1),
            "avg_engagement_rate": round(0.03 + (i % 6) * 0.01, 3),
            "strengths": [style_data[0], "꾸준한 업로드"],
            "ai_summary": f"{style_data[1]} 크리에이터. 구독자 {follower:,}명으로 {style_data[0]}.",
        })
    return profiles


def build_ad_performances(
    creators: list[dict],
    items: list[dict],
) -> list[dict]:
    # 데모용 성과 데이터 — VIS 가드레일(1000 조회수) 통과 + 다양한 등급 분포
    # (creator_idx, item_idx, view_count, eng_rate, comment_rate)
    demo_data = [
        (4,  4,  38000, 0.072, 0.006),   # S급 예상 (~95점)
        (5,  5,  52000, 0.065, 0.007),   # S급 예상 (~98점)
        (3,  3,  21000, 0.058, 0.005),   # A급 예상 (~87점)
        (6,  6,  14000, 0.055, 0.005),   # A급 예상 (~82점)
        (2,  2,   8500, 0.048, 0.004),   # B급 예상 (~74점)
        (7,  7,   5200, 0.042, 0.003),   # B급 예상 (~67점)
        (1,  1,   3100, 0.038, 0.003),   # C급 예상 (~58점)
        (0,  0,   1800, 0.035, 0.002),   # C급 예상 (~51점)
        (4,  1,  29000, 0.061, 0.006),   # A급 예상 (~89점)
        (2,  3,   7200, 0.044, 0.004),   # B급 예상 (~70점)
    ]
    performances = []
    for creator_idx, item_idx, view_count, eng_rate, comment_rate in demo_data:
        creator = creators[creator_idx]
        item = items[item_idx]
        like_count = int(view_count * (eng_rate - comment_rate))
        comment_count = int(view_count * comment_rate)
        performances.append({
            "id": str(uuid4()),
            "created_at": now(),
            "application_id": f"mock_app_{creator_idx}_{item_idx}",
            "item_id": item["id"],
            "creator_id": creator["id"],
            "provider_id": item["provider_id"],
            "video_url": f"https://youtube.com/shorts/{uuid4().hex[:11]}",
            "video_id": uuid4().hex[:11],
            "title": f"[전통문화] {item['title']} 소개 | {creator['name']}",
            "thumbnail_url": "",
            "view_count": view_count,
            "like_count": like_count,
            "comment_count": comment_count,
            "duration_seconds": 45,
            "is_shorts": True,
            "engagement_rate": round((like_count + comment_count) / view_count, 4),
            "published_at": now(),
        })
    return performances


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    creators = build_creators()
    providers = [
        make_user("provider01@example.com", "경북문화재단", "provider"),
        make_user("provider02@example.com", "서울전통문화센터", "provider"),
    ]
    users = creators + providers
    items = build_items(providers[0]["id"])
    youtube_profiles = build_youtube_profiles(creators)
    ad_performances = build_ad_performances(creators, items)

    write_jsonl(DATA_DIR / "users.jsonl", users)
    write_jsonl(DATA_DIR / "cultural_items.jsonl", items)
    write_jsonl(DATA_DIR / "youtube_profiles.jsonl", youtube_profiles)
    write_jsonl(DATA_DIR / "ad_performances.jsonl", ad_performances)
    print(
        f"Seed complete: {len(users)} users, {len(items)} items, "
        f"{len(youtube_profiles)} youtube profiles, "
        f"{len(ad_performances)} ad performances"
    )


if __name__ == "__main__":
    main()
