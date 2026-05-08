# 힙트래디션 API 명세서

Last updated: 2026-05-08

## Base URL

| 환경 | URL |
|------|-----|
| 서버 (AWS) | `http://[서버IP]:8000/api/v1` |
| 로컬 테스트 | `http://localhost:8080/api/v1` |
| Swagger UI | `http://[서버IP]:8000/docs` |

---

## 공통

- 인증이 필요한 API는 헤더에 `Authorization: Bearer {access_token}` 포함
- 토큰 만료 시 `401` 반환 → 재로그인 필요
- 토큰 유효기간: **24시간**

---

## 인증 (Auth)

### POST `/auth/register` — 이메일 회원가입

```
Request Body:
{
  "email": "user@example.com",
  "password": "password123",   // 8자 이상
  "name": "홍길동",            // 선택, 없으면 이메일 앞부분 사용
  "role": "creator"            // "creator" | "editor" | "provider"
}

role 설명:
- creator: 크리에이터 가입 경로
- editor: 에디터 가입 경로. 백엔드는 내부적으로 provider로 저장하고 /auth/me에서도 provider로 반환
- provider: editor와 동일한 백엔드 역할

Response 201: 빈 바디
Response 409: 이미 등록된 이메일
```

### POST `/auth/login` — 이메일 로그인

```
Request Body:
{
  "email": "user@example.com",
  "password": "password123"
}

Response 200:
{ "access_token": "eyJ..." }

Response 401: 이메일 또는 비밀번호 오류
```

### POST `/auth/google-login` — Google 소셜 로그인

신규 유저는 자동 가입하지 않고 404를 반환. 프론트는 회원가입 화면으로 이동시킨다. 기존 유저면 로그인.

```
Request Body:
{ "id_token": "구글에서받은ID토큰" }

Response 200:
{ "access_token": "eyJ..." }

Response 404:
{ "detail": "가입되지 않은 사용자입니다" }

Response 401: 토큰 검증 실패
```

### GET `/auth/me` — 내 정보 조회 🔒

```
Response 200:
{
  "id": "user_abc123",
  "email": "user@example.com",
  "name": "홍길동",
  "created_at": "2026-05-08T00:00:00Z",
  "gender": "여성",
  "contact": "010-0000-0000",
  "birth_date": "1999-03-15",
  "preferred_content_types": ["숏폼"],
  "role": "creator",            // "creator" | "provider" (editor 가입자는 provider로 반환)
  "category_tags": ["먹방"],
  "personality_tags": ["친근한"],
  "content_style_tags": ["고퀄리티"],
  "platform": "youtube_shorts"
}
```

### PATCH `/auth/profile` — 프로필 수정 🔒

보내지 않은 필드는 변경되지 않음.

```
Request Body (모든 필드 선택):
{
  "name": "홍길동",
  "gender": "남성",             // "남성" | "여성" | "비공개"
  "contact": "010-0000-0000",
  "birth_date": "1999-03-15",
  "preferred_content_types": ["숏폼"],
  "category_tags": ["먹방", "여행"],
  "personality_tags": ["친근한", "진정성 있는"],
  "content_style_tags": ["고퀄리티", "MBTI F"],
  "role": "creator",            // "creator" | "editor" | "provider" (editor는 provider로 저장)
  "platform": "youtube_shorts", // "youtube_shorts" | "tiktok" | "instagram_reels"
  "follower_count": 22000,
  "avg_views": 1100,
  "completion_rate": 0.95       // 0.0 ~ 1.0
}

Response 200: GET /auth/me 와 동일한 형태
```

---

## 태그 (Tags)

### GET `/tags` — 태그 전체 목록

온보딩 태그 선택 화면에서 사용.

```
Response 200:
{
  "category_tags": ["게임", "메이크업", "힐링", "브이로그", "소통", "요리",
                    "먹방", "베이킹", "뉴스", "음악", "여행", "키즈", "리뷰",
                    "교육/지식", "DIY", "운동", "자기계발"],
  "personality_tags": ["친근한", "진정성 있는", "스토리텔링", "공감능력",
                       "꾸준한", "실행력 있는", "추진력", "편집을 잘하는",
                       "차별화", "트렌디한", "전문성 있는", "팬층이 탄탄한",
                       "비주얼적인", "독특한 아이디어"],
  "content_style_tags": ["자막 중심", "TTS", "더빙", "다이나믹", "정갈한",
                         "차분한", "하이 텐션", "병맛", "직설적인", "실험적인",
                         "튜토리얼성", "정보전달", "관찰형", "미스터리",
                         "고퀄리티", "유머스러운", "MBTI T", "MBTI F", "소통이 활발한"]
}
```

---

## 문화 소재 공고 (Items)

### GET `/items` — 공고 목록

```
Query Parameters (선택):
  region=경북
  category=공예
  sort=created_desc         // coverage_asc | coverage_desc | created_desc
  search=안동

Response 200:
{ "items": [ { ...item }, ... ] }
```

Item 필드:
```json
{
  "id": "cult_abc123",
  "title": "안동 하회탈",
  "category": "공예",
  "region": "경북",
  "description": "...",
  "tags": ["탈", "안동"],
  "budget": "프로젝트 제작 지원금 50만원",
  "min_subscribers": 10000,
  "start_date": "2026-05-10",
  "end_date": "2026-06-30",
  "status": "active",
  "content_count": 0,
  "created_at": "2026-05-08T00:00:00Z"
}
```

### GET `/items/feed` — 개인화 피드 🔒 (크리에이터용)

```
Response 200:
{
  "feed": [
    {
      "group_id": "subscriber_range",
      "title": "구독자 만명대 유튜버가 많이 찾아요!",
      "items": [ { ...item }, ... ]
    },
    {
      "group_id": "category_match",
      "title": "먹방 콘텐츠 유튜버가 많이 찾아요!",
      "items": [ ... ]
    },
    {
      "group_id": "trending",
      "title": "요즘 크리에이터들이 많이 지원해요!",
      "items": [ ... ]
    }
  ]
}
```

### GET `/items/recommended` — AI 추천 공고 🔒 (크리에이터용)

Gemini가 크리에이터 프로필 분석 후 최적 소재 5개 + 이유 반환.

```
Response 200:
{
  "items": [
    {
      ...item,
      "ai_match_score": 87,
      "ai_reason": "먹방 콘텐츠와 자연스럽게 연결되는 소재예요...",
      "ai_content_hook": "안동 구시장에서 찜닭 먹방 + 역사 한 스푼"
    }
  ]
}
```

### GET `/items/{item_id}` — 공고 상세 + 브리핑

```
Response 200:
{
  "item": {
    ...item,
    "briefing": {          // null이면 아직 생성 중
      "sections": {
        "core_context": "역사적 배경...",
        "characters": "주요 요소...",
        "cautions": "자주 틀리는 정보...",
        "connected_stories": "흥미로운 에피소드...",
        "nearby": "주변 장소/음식..."
      }
    }
  }
}
```

### POST `/items` — 공고 등록 🔒 (광고주용)

```
Request Body:
{
  "title": "안동 하회탈",
  "category": "공예",
  "region": "경북",
  "description": "설명",
  "tags": ["탈", "안동"],
  "budget": "제작 지원금 50만원",
  "min_subscribers": 10000,
  "reference_facts": ["국보 제121호", "고려시대 제작"],
  "nearby_spots": ["하회마을", "병산서원"],
  "start_date": "2026-05-10",
  "end_date": "2026-06-30"
}

Response 201:
{ "item": { "id": "cult_abc123", ... } }
```

### GET `/items/my` — 내가 등록한 공고 목록 🔒 (에디터용)

```
Query:
  status=active | inactive

Response 200:
{
  "items": [
    {
      ...item,
      "applicant_count": 3
    }
  ]
}
```

### GET `/items/my/stats` — 내 공고 통계 🔒 (에디터용)

```
Response 200:
{
  "total_items": 4,
  "active_items": 3,
  "inactive_items": 1,
  "total_applicants": 12,
  "approved_applicants": 3
}
```

### PUT `/items/{item_id}` — 공고 수정 🔒 (등록자만)

모든 필드 선택 전송. Response 200: `{ "item": { ... } }`

### DELETE `/items/{item_id}` — 공고 삭제 🔒 (등록자만)

Response 204: 빈 바디

---

## 브리핑 (Briefings)

### GET `/items/{item_id}/briefing` — 브리핑 단독 조회

```
Response 200: { "briefing": { "sections": { ... } } }
Response 404: 아직 생성 안 됨
```

### POST `/items/{item_id}/briefing/regenerate` — 브리핑 재생성 🔒 (등록자만)

```
Response 201: { "briefing": { ... } }
```

---

## 지원 / 매칭 (Applications)

### POST `/applications` — 공고 지원 신청 🔒

공고 상세페이지에서 "지원하기" 버튼 클릭 시 호출. 중복 신청은 409.

```
Request Body:
{ "post_id": "cult_abc123" }

Response 201:
{
  "application_id": "appl_abc123",
  "post_id": "cult_abc123",
  "status": "applied",
  "created_at": "2026-05-09T00:00:00Z"
}

Response 409:
{ "detail": "이미 신청한 공고입니다" }
```

### POST `/items/{item_id}/apply` — 공고 지원 🔒 (크리에이터용)

```
Request Body:
{ "message": "지원 메시지 (선택)" }

Response 201:
{
  "application": {
    "id": "appl_abc123",
    "status": "pending",
    "score": 60,
    "score_breakdown": {
      "category_match": 40,
      "region_match": 0,
      "avg_views_norm": 10,
      "culture_experience": 5,
      "completion_rate": 5
    }
  }
}
Response 409: 이미 지원함
```

### GET `/items/{item_id}/applicants` — 지원자 목록 🔒 (광고주만)

```
Query: sort=score (기본) | created

Response 200:
{
  "applicants": [
    {
      "id": "appl_abc123",
      "creator_id": "user_abc123",
      "creator_name": "혜원",
      "creator_email": "...",
      "category_tags": ["먹방"],
      "personality_tags": ["친근한"],
      "thumbnail_url": "",
      "subscriber_count": 22000,
      "channel_url": "https://youtube.com/@...",
      "score": 60,
      "score_breakdown": { ... },
      "message": "지원 메시지",
      "status": "pending"
    }
  ]
}
```

### PATCH `/applications/{app_id}` — 지원 승인/거절 🔒 (광고주만)

```
Request Body:
{ "status": "approved" }   // "approved" | "rejected"

Response 200: { "application": { "status": "approved", ... } }
```

### GET `/my/applications` — 내 지원 내역 🔒

```
Response 200: { "applications": [ { ...application }, ... ] }
```

### GET `/applications/me` — 참여 콘텐츠 목록 조회 🔒

```
Query:
  status=applied | in_progress | completed

Response 200:
{
  "applications": [
    {
      "application_id": "appl_abc123",
      "post_id": "cult_abc123",
      "status": "applied",
      "post": {
        "title": "공고 제목",
        "subtitle": "공고 설명",
        "reward": "제작 지원금 50만원",
        "deadline": "2026-06-01",
        "thumbnail_url": ""
      },
      "created_at": "2026-05-09T00:00:00Z"
    }
  ]
}
```

### GET `/my/stats` — 마이페이지 참여 콘텐츠 통계 🔒

```
Response 200:
{
  "applied": 12,
  "approved": 3,
  "completed": 1
}
```

---

## 팩트체크 (Factcheck)

### POST `/factcheck` — 대본 팩트체크 🔒

```
Request Body:
{
  "item_id": "cult_abc123",
  "text": "검증할 대본 텍스트"
}

Response 200:
{
  "fact_check": {
    "result": {
      "issues_count": 1,
      "issues": [
        {
          "original": "잘못된 부분",
          "correction": "올바른 내용",
          "severity": "high"    // high | medium | low
        }
      ],
      "passed_facts": ["정확한 부분"]
    }
  }
}
```

### GET `/factcheck/history` — 내 팩트체크 기록 🔒

```
Response 200: { "history": [ ... ] }
```

---

## AI 채팅 (Chat)

### POST `/chat` — AI 어시스턴트 🔒

Deprecated. 현재 앱에서는 일반 채팅을 사용하지 않음.
공고문 기반 크리에이터 추천은 `POST /creators/match-for-item/{item_id}` 사용.

전통문화 콘텐츠 기획, 소재 추천, 촬영 팁 등을 물어볼 수 있음.
백엔드가 Gemini를 대리 호출 — 프론트에서 Gemini 직접 호출 금지.

```
Request Body:
{ "message": "안동 하회탈로 어떤 영상 만들면 좋을까요?" }

Response 200:
{ "reply": "AI 답변 텍스트" }
```

---

## YouTube 연동

### POST `/youtube/connect` — 채널 연동 + AI 분석 🔒

```
Request Body:
{ "channel_url": "https://youtube.com/@채널명" }

Response 200:
{
  "profile": {
    "channel_name": "채널명",
    "subscriber_count": 22000,
    "video_count": 150,
    "category_tags": ["먹방"],
    "content_style": "먹방/여행",
    "target_audience": "20-30대",
    "shorts_ratio": 0.7,
    "avg_engagement_rate": 0.048,
    "ai_summary": "AI 분석 요약"
  }
}
Response 404: 채널 없음
```

### GET `/youtube/profile/me` — 내 유튜브 프로필 🔒

```
Response 200:
{
  "profile": {
    "channel_name": "채널명",
    "subscriber_count": 22000,
    "video_count": 120,
    "audience_age_groups": ["20대", "30대"],
    "audience_gender": "여성 위주",
    "audience_demographics_raw": {"20대": 64.0, "30대": 21.0},
    "total_watch_hours": 8.4
  }
}
Response 404: 연동 안 됨
```

### GET `/youtube/profile/{creator_id}` — 특정 크리에이터 유튜브 프로필

---

## 광고 성과 (Ad Performance)

### POST `/ad-performance` — 성과 영상 등록 🔒

승인된 지원 건에 대해 완성된 영상 URL 제출.

```
Request Body:
{
  "application_id": "appl_abc123",
  "video_url": "https://youtube.com/shorts/abc"
}

Response 200:
{
  "performance": {
    "view_count": 45000,
    "like_count": 2100,
    "comment_count": 380,
    "engagement_rate": 0.055,
    "is_shorts": true
  }
}
Response 404: 지원 내역 없음 또는 영상 없음
Response 403: 본인 지원 아님
```

### GET `/ad-performance/my` — 내 성과 목록 🔒

### GET `/ad-performance/provider` — 광고주 성과 대시보드 🔒

```
Response 200:
{
  "total_ads": 3,
  "avg_engagement_rate": 0.048,
  "performances": [ ... ]
}
```

---

## 크리에이터 탐색 (Creators)

### GET `/creators` — 크리에이터 목록 🔒 (광고주용)

```
Query Parameters (선택):
  category=먹방
  min_subscribers=10000

정렬:
  포트폴리오 등급, 과거 광고 성과, VIS/CPS와 무관하게 등록 순으로 반환.
  포트폴리오는 개별 프로필(`/creators/{creator_id}/portfolio`)에서 확인.

Response 200:
{
  "creators": [
    {
      "id": "user_abc123",
      "name": "혜원",
      "category_tags": ["먹방"],
      "subscriber_count": 22000,
      "avg_engagement_rate": 0.048,
      "content_style": "먹방/여행",
      "ai_summary": "...",
      "shorts_ratio": 0.7,
      "channel_url": "https://youtube.com/@...",
      "thumbnail_url": "",
      "portfolio_rank": "우수",
      "portfolio_summary": "S급 1편 · A급 2편 광고 성과",
      "tier_distribution": {"S": 1, "A": 2, "B": 0, "C": 0, "D": 0}
    }
  ]
}
```

### POST `/creators/match-for-item/{item_id}` — 소재별 크리에이터 AI 매칭 🔒

광고주가 본인이 등록한 소재에 어울리는 크리에이터를 추천받는다.
매칭/정렬은 시청자 나이대/성별, 콘텐츠 유형, 채널 강점/스타일 기준이며 포트폴리오 등급과 과거 광고 성과는 반영하지 않는다.
응답은 `ai_match_score` 내림차순이며, 프론트는 카드에 "매칭도 92%"처럼 표시한다.

```
Response 200:
{
  "matches": [
    {
      "creator_id": "user_abc123",
      "name": "혜원",
      "channel_name": "혜원의 전통 부엌",
      "subscriber_count": 22000,
      "portfolio": {
        "rank": "우수",
        "summary": "S급 1편 · A급 2편 광고 성과",
        "tier_distribution": {"S": 1, "A": 2, "B": 0, "C": 0, "D": 0}
      },
      "ai_match_score": 92,
      "ai_reason": "추천 이유",
      "expected_outcome": "예상 강점"
    }
  ],
  "item": {"id": "item_id", "title": "소재명"}
}
```

### GET `/creators/{creator_id}/portfolio` — 크리에이터 포트폴리오

광고주가 개별 프로필에 들어가서 확인하는 광고 성과 포트폴리오.

```
Response 200:
{
  "creator": { "id": "...", "name": "혜원", "category_tags": ["먹방"] },
  "youtube_profile": { ... },
  "portfolio": {
    "total_ads": 3,
    "tier_distribution": {"S": 1, "A": 2, "B": 0, "C": 0, "D": 0},
    "best_score": 96.5,
    "average_score": 84.2,
    "rank": "우수",
    "summary": "S급 1편 · A급 2편 광고 성과",
    "scores": [96.5, 84.2, 72.1]
  },
  "ad_history": [
    {
      "video_url": "...",
      "thumbnail_url": "",
      "view_count": 45000,
      "is_shorts": true,
      "vis": 96.5,
      "vis_grade": "S"
    }
  ]
}
Response 404: 크리에이터 없음
```

---

## 대시보드 (Dashboard)

### GET `/dashboard/coverage` — 소재별 콘텐츠 수

### GET `/dashboard/regions` — 지역별 통계

### GET `/dashboard/categories` — 카테고리별 통계

---

## 헬스체크

```
GET /health  →  { "status": "ok" }
```
