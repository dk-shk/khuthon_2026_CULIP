# 힙트래디션 (HipTradition) — 프로젝트 개발 명세서

## 프로젝트 개요

전통문화 × 숏폼 크리에이터 매칭 플랫폼.
AI가 "기획자"가 아니라 **"문화 번역기"**로 작동하여, 어렵고 접근 불가능한 전통문화 지식을 크리에이터가 바로 활용할 수 있는 형태로 변환한다.

### 핵심 차별점 (vs 태그바이 같은 기존 인플루언서 매칭)
- AI 문화 브리핑: 학술자료/문화재청 정보를 크리에이터가 이해할 수 있는 수준으로 번역
- AI 팩트체크: 크리에이터 대본의 문화적 오류를 사전에 검출
- 문화 다양성 대시보드: 아직 다뤄지지 않은 소재를 우선 추천 (예산 많은 쪽 우선이 아님)
- 크리에이터 적합도 스코어링: 팔로워 수가 아닌 문화 적합도 기반 매칭

---

## 기술 스택

| 구분 | 기술 |
|------|------|
| 백엔드 | FastAPI (Python) |
| 프론트엔드 | Flutter (다른 팀원이 담당) |
| AI | Anthropic Claude API (claude-sonnet-4-20250514) |
| 저장소 | JSONL 파일 기반 (DB 없음) |
| 배포 | Docker → AWS |
| 인증 | 이미 구현 완료 |

---

## 디렉토리 구조

```
backend/
├── main.py                     # FastAPI 앱 진입점, 라우터 등록
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env                        # ANTHROPIC_API_KEY 등
│
├── routers/
│   ├── auth.py                 # [이미 구현됨] 로그인/회원가입
│   ├── items.py                # 문화 소재 CRUD
│   ├── briefings.py            # AI 문화 브리핑 생성/조회
│   ├── factcheck.py            # AI 팩트체크
│   ├── applications.py         # 크리에이터 지원/매칭
│   └── dashboard.py            # 문화 다양성 대시보드
│
├── services/
│   ├── claude_service.py       # Claude API 호출 공통 모듈
│   ├── briefing_service.py     # 브리핑 생성 로직 + 프롬프트
│   ├── factcheck_service.py    # 팩트체크 로직 + 프롬프트
│   └── scoring_service.py      # 크리에이터 적합도 스코어 계산
│
├── models/
│   ├── schemas.py              # Pydantic 모델 전체
│   └── enums.py                # 카테고리, 지역 등 enum
│
├── storage/
│   ├── jsonl_store.py          # JSONL 읽기/쓰기/검색 유틸
│   └── data/                   # JSONL 파일 저장 디렉토리
│       ├── users.jsonl
│       ├── cultural_items.jsonl
│       ├── briefings.jsonl
│       ├── fact_checks.jsonl
│       └── applications.jsonl
│
└── mock/
    ├── seed_data.py            # mock 데이터 생성 스크립트
    ├── mock_creators.json      # 크리에이터 15명 샘플
    └── mock_items.json         # 문화 소재 10개 샘플
```

---

## 데이터 스키마 (JSONL 레코드 구조)

### users.jsonl
```json
{
  "id": "user_001",
  "email": "creator@example.com",
  "name": "전통탐구생활",
  "role": "creator",            // "creator" | "provider" (지자체/광고주)
  "created_at": "2026-05-08T10:00:00Z",
  // creator 전용 필드
  "category_tags": ["교육", "역사", "브이로그"],
  "region": "경북",
  "follower_count": 12000,
  "avg_views": 8500,
  "past_culture_content_count": 7,
  "completion_rate": 0.85,
  "platform": "youtube_shorts"  // "youtube_shorts" | "tiktok" | "instagram_reels"
}
```

### cultural_items.jsonl
```json
{
  "id": "item_001",
  "provider_id": "user_010",
  "title": "안동 하회탈",
  "category": "공예",           // enum: 공예, 음식, 공연, 건축, 의례, 음악, 무용, 복식
  "region": "경북",
  "description": "고려시대 제작 추정, 현존하는 한국 최고의 탈...",
  "tags": ["탈", "안동", "국보", "풍자", "탈놀이"],
  "reference_facts": [
    "고려시대(12세기경) 제작 추정",
    "오리나무로 제작",
    "별신굿(마을 제사)에서 사용",
    "양반탈의 입이 턱과 분리되어 있음",
    "국보 제121호"
  ],
  "nearby_spots": ["안동 찜닭골목", "병산서원", "안동소주 전통 양조장"],
  "content_count": 0,           // 이 소재로 만들어진 콘텐츠 수
  "created_at": "2026-05-08T10:00:00Z",
  "status": "active"
}
```

### briefings.jsonl
```json
{
  "id": "brief_001",
  "item_id": "item_001",
  "content": "## AI 문화 브리핑: 안동 하회탈\n\n### 핵심 맥락\n...",
  "sections": {
    "core_context": "...",
    "characters": "...",
    "cautions": "...",
    "connected_stories": "...",
    "nearby": "..."
  },
  "generated_at": "2026-05-08T10:05:00Z",
  "model": "claude-sonnet-4-20250514"
}
```

### fact_checks.jsonl
```json
{
  "id": "fc_001",
  "item_id": "item_001",
  "creator_id": "user_001",
  "input_text": "하회탈은 조선시대에 만들어진 나무 탈로, 축제 때 쓰이던...",
  "result": {
    "issues_count": 2,
    "issues": [
      {
        "original": "조선시대에 만들어진",
        "correction": "고려시대(12세기경) 제작으로 추정됩니다. 조선시대에는 사용된 것입니다.",
        "severity": "high"
      },
      {
        "original": "축제 때 쓰이던",
        "correction": "원래는 별신굿(마을 제사)에서 사용되었습니다.",
        "severity": "medium"
      }
    ],
    "passed_facts": ["나무 탈 → 정확 (오리나무 재질)"]
  },
  "checked_at": "2026-05-08T11:00:00Z"
}
```

### applications.jsonl
```json
{
  "id": "app_001",
  "item_id": "item_001",
  "creator_id": "user_001",
  "status": "pending",          // "pending" | "approved" | "rejected"
  "score": 82,
  "score_breakdown": {
    "category_match": 40,
    "region_match": 20,
    "avg_views_norm": 12,
    "culture_experience": 6,
    "completion_rate": 4
  },
  "message": "안동 지역에서 활동 중이고, 탈놀이 관련 콘텐츠를 3편 만든 경험이 있습니다.",
  "applied_at": "2026-05-08T12:00:00Z",
  "reviewed_at": null
}
```

---

## API 엔드포인트 명세

### 1. 문화 소재 (routers/items.py)

| Method | Path | 설명 |
|--------|------|------|
| POST | `/api/items` | 소재 등록 (provider 전용). 등록 시 자동으로 AI 브리핑 생성 트리거 |
| GET | `/api/items` | 소재 목록 조회. 쿼리: `?region=경북&category=공예&sort=coverage_asc` |
| GET | `/api/items/{item_id}` | 소재 상세 조회 (브리핑 포함) |
| PUT | `/api/items/{item_id}` | 소재 수정 (provider 전용) |
| DELETE | `/api/items/{item_id}` | 소재 삭제 (provider 전용) |

### 2. AI 문화 브리핑 (routers/briefings.py)

| Method | Path | 설명 |
|--------|------|------|
| GET | `/api/items/{item_id}/briefing` | 해당 소재의 AI 브리핑 조회 |
| POST | `/api/items/{item_id}/briefing/regenerate` | 브리핑 재생성 (provider 전용) |

### 3. AI 팩트체크 (routers/factcheck.py)

| Method | Path | 설명 |
|--------|------|------|
| POST | `/api/factcheck` | 팩트체크 요청. body: `{ "item_id": "...", "text": "대본 텍스트" }` |
| GET | `/api/factcheck/history?creator_id=...` | 내 팩트체크 이력 조회 |

### 4. 크리에이터 지원/매칭 (routers/applications.py)

| Method | Path | 설명 |
|--------|------|------|
| POST | `/api/items/{item_id}/apply` | 크리에이터가 소재에 지원 |
| GET | `/api/items/{item_id}/applicants?sort=score` | 지원자 목록 (provider 전용, 스코어 순) |
| PATCH | `/api/applications/{app_id}` | 지원 승인/거절. body: `{ "status": "approved" }` |
| GET | `/api/my/applications` | 내가 지원한 목록 (creator 전용) |

### 5. 대시보드 (routers/dashboard.py)

| Method | Path | 설명 |
|--------|------|------|
| GET | `/api/dashboard/coverage` | 문화 소재별 콘텐츠 커버리지 현황 |
| GET | `/api/dashboard/regions` | 지역별 소재 분포 + 콘텐츠 수 |
| GET | `/api/dashboard/categories` | 카테고리별 통계 |

---

## 핵심 서비스 로직

### claude_service.py — Claude API 공통 모듈

```python
import httpx
import os

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
MODEL = "claude-sonnet-4-20250514"

async def call_claude(system_prompt: str, user_message: str) -> str:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "content-type": "application/json",
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": MODEL,
                "max_tokens": 4096,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_message}]
            }
        )
        data = response.json()
        return data["content"][0]["text"]
```

### briefing_service.py — AI 문화 브리핑 생성

```python
BRIEFING_SYSTEM_PROMPT = """
당신은 한국 전통문화 전문가이자 크리에이터 브리핑 작성자입니다.
소재 제공자가 등록한 문화 소재 정보를 바탕으로,
숏폼 크리에이터가 바로 활용할 수 있는 '문화 브리핑'을 작성합니다.

반드시 아래 섹션을 포함하세요:

1. **핵심 맥락** — 이 전통이 왜 중요한지, 역사적 배경 (3-5문장)
2. **캐릭터/구성요소** — 주요 요소별 설명과 숨겨진 의미
3. **주의사항 (팩트체크)** — 흔히 틀리는 사실들 (❌ 잘못된 정보 → ⭕ 올바른 정보)
4. **연결 가능한 이야기** — 흥미로운 에피소드, 인물, 역사적 사건
5. **근처 연계 소재** — 함께 다룰 수 있는 주변 장소/음식/체험

톤: 학술적이지 않게, 20대 크리에이터가 읽기 편한 말투로.
JSON으로 응답하세요.
"""

async def generate_briefing(item: dict) -> dict:
    user_msg = f"""
소재명: {item['title']}
카테고리: {item['category']}
지역: {item['region']}
설명: {item['description']}
태그: {', '.join(item['tags'])}
참고 사실: {chr(10).join(item['reference_facts'])}
"""
    result = await call_claude(BRIEFING_SYSTEM_PROMPT, user_msg)
    return json.loads(result)
```

### factcheck_service.py — AI 팩트체크

```python
FACTCHECK_SYSTEM_PROMPT = """
당신은 한국 전통문화 팩트체커입니다.
크리에이터가 작성한 대본/자막 텍스트를 검토하여 문화적 오류를 찾아냅니다.

아래 '기준 사실'을 참고하여 텍스트의 정확성을 검증하세요.

응답 형식 (JSON):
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

severity 기준:
- high: 역사적 시대, 기원, 지정 등급 등 핵심 사실 오류
- medium: 용도, 맥락, 의미 해석 오류
- low: 미세한 뉘앙스 차이, 생략으로 인한 오해 소지
"""

async def check_facts(item: dict, creator_text: str) -> dict:
    user_msg = f"""
[기준 사실 - {item['title']}]
{chr(10).join(f'- {fact}' for fact in item['reference_facts'])}

[크리에이터 텍스트]
{creator_text}
"""
    result = await call_claude(FACTCHECK_SYSTEM_PROMPT, user_msg)
    return json.loads(result)
```

### scoring_service.py — 크리에이터 적합도 스코어

```python
def calculate_score(creator: dict, item: dict) -> dict:
    score = 0
    breakdown = {}

    # 1. 카테고리 일치 (40점 만점)
    creator_tags = set(creator.get("category_tags", []))
    item_tags = set(item.get("tags", []))
    # 카테고리 enum 매핑도 포함
    item_category = item.get("category", "")
    overlap = len(creator_tags & (item_tags | {item_category}))
    category_score = min(40, overlap * 20)
    breakdown["category_match"] = category_score
    score += category_score

    # 2. 지역 일치 (20점)
    region_score = 20 if creator.get("region") == item.get("region") else 0
    breakdown["region_match"] = region_score
    score += region_score

    # 3. 평균 조회수 정규화 (20점 만점, 기준: 50000)
    avg_views = creator.get("avg_views", 0)
    views_score = min(20, int((avg_views / 50000) * 20))
    breakdown["avg_views_norm"] = views_score
    score += views_score

    # 4. 문화 콘텐츠 경험 (10점 만점, 기준: 10건)
    culture_count = creator.get("past_culture_content_count", 0)
    culture_score = min(10, culture_count)
    breakdown["culture_experience"] = culture_score
    score += culture_score

    # 5. 완성률 (10점)
    completion = creator.get("completion_rate", 0)
    completion_score = int(completion * 10)
    breakdown["completion_rate"] = completion_score
    score += completion_score

    return {"score": score, "breakdown": breakdown}
```

### jsonl_store.py — JSONL 저장소 유틸

```python
import json
import os
from pathlib import Path
from typing import Optional
import uuid
from datetime import datetime

DATA_DIR = Path("storage/data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

def _get_path(collection: str) -> Path:
    return DATA_DIR / f"{collection}.jsonl"

def read_all(collection: str) -> list[dict]:
    path = _get_path(collection)
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def find_by_id(collection: str, record_id: str) -> Optional[dict]:
    for record in read_all(collection):
        if record.get("id") == record_id:
            return record
    return None

def find_by_field(collection: str, field: str, value) -> list[dict]:
    return [r for r in read_all(collection) if r.get(field) == value]

def insert(collection: str, record: dict) -> dict:
    if "id" not in record:
        record["id"] = f"{collection[:4]}_{uuid.uuid4().hex[:8]}"
    if "created_at" not in record:
        record["created_at"] = datetime.utcnow().isoformat() + "Z"
    path = _get_path(collection)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record

def update(collection: str, record_id: str, updates: dict) -> Optional[dict]:
    records = read_all(collection)
    updated = None
    for i, r in enumerate(records):
        if r.get("id") == record_id:
            records[i].update(updates)
            updated = records[i]
            break
    if updated:
        _write_all(collection, records)
    return updated

def delete(collection: str, record_id: str) -> bool:
    records = read_all(collection)
    filtered = [r for r in records if r.get("id") != record_id]
    if len(filtered) < len(records):
        _write_all(collection, filtered)
        return True
    return False

def count_by_field(collection: str, field: str) -> dict:
    """필드 값별 카운트 집계"""
    counts = {}
    for r in read_all(collection):
        val = r.get(field, "unknown")
        counts[val] = counts.get(val, 0) + 1
    return counts

def _write_all(collection: str, records: list[dict]):
    path = _get_path(collection)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
```

---

## 구현 우선순위 (13시간 기준)

### Phase 1 — 핵심 인프라 (2시간)
1. `jsonl_store.py` 완성
2. `schemas.py` Pydantic 모델 전부 정의
3. `claude_service.py` 완성 및 테스트
4. mock 데이터 생성 (`seed_data.py` 실행)

### Phase 2 — 핵심 기능 (4시간)
5. `POST /api/items` + 소재 등록 시 AI 브리핑 자동 생성
6. `GET /api/items/{item_id}/briefing` 브리핑 조회
7. `POST /api/factcheck` 팩트체크 기능
8. `GET /api/items` 소재 목록 (필터, 커버리지 정렬)

### Phase 3 — 매칭 시스템 (3시간)
9. `scoring_service.py` 스코어 계산
10. `POST /api/items/{item_id}/apply` 크리에이터 지원
11. `GET /api/items/{item_id}/applicants?sort=score` 지원자 목록
12. `PATCH /api/applications/{app_id}` 승인/거절

### Phase 4 — 대시보드 + 배포 (3시간)
13. 대시보드 API 3개
14. Docker 빌드 및 AWS 배포
15. Flutter 프론트와 연동 테스트

### Phase 5 — 여유 시간 (1시간)
16. 에러 핸들링, 엣지 케이스 처리
17. 데모 시나리오 점검

---

## Docker 설정

### Dockerfile
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### docker-compose.yml
```yaml
version: "3.8"
services:
  api:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./storage/data:/app/storage/data
    env_file:
      - .env
    restart: unless-stopped
```

### requirements.txt
```
fastapi==0.115.0
uvicorn==0.30.0
httpx==0.27.0
pydantic==2.9.0
python-dotenv==1.0.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9
```

---

## 환경변수 (.env)

```
ANTHROPIC_API_KEY=sk-ant-...
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

---

## Mock 데이터 가이드

`seed_data.py`로 생성할 것:

### 크리에이터 15명 (다양한 분포)
- 지역: 서울 5, 경북 3, 전남 2, 부산 2, 제주 1, 충남 1, 강원 1
- 카테고리: 먹방 3, 교육 3, 브이로그 3, ASMR 2, 여행 2, 뷰티 1, 음악 1
- 팔로워: 1,000 ~ 500,000 범위로 분산
- 문화 콘텐츠 경험: 0 ~ 15건
- 완성률: 0.5 ~ 1.0

### 문화 소재 10개
- 안동 하회탈 (공예, 경북)
- 종묘제례악 (음악, 서울)
- 나전칠기 (공예, 전남)
- 제주 해녀 물질 (의례, 제주)
- 강강술래 (무용, 전남)
- 한산모시짜기 (공예, 충남)
- 안동 찜닭 (음식, 경북)
- 경복궁 수문장 교대의식 (의례, 서울)
- 판소리 (공연, 전남)
- 봉산탈춤 (공연, 황해도→서울 전승)

각 소재에 `reference_facts` 3~6개, `tags` 3~5개 포함.

---

## Flutter 프론트엔드 연동 참고

### API Base URL
```
// 개발 중
const baseUrl = "http://localhost:8000/api";

// 배포 후
const baseUrl = "http://<AWS_IP>:8000/api";
```

### 주요 화면 → API 매핑
| Flutter 화면 | 호출 API |
|-------------|---------|
| 로그인/회원가입 | `POST /api/auth/...` (이미 구현) |
| 소재 탐색 (크리에이터) | `GET /api/items` |
| 소재 상세 + 브리핑 | `GET /api/items/{id}` + `GET /api/items/{id}/briefing` |
| 소재 지원 | `POST /api/items/{id}/apply` |
| 내 지원 현황 | `GET /api/my/applications` |
| 소재 등록 (광고주) | `POST /api/items` |
| 지원자 관리 (광고주) | `GET /api/items/{id}/applicants` |
| 팩트체크 | `POST /api/factcheck` |
| 대시보드 | `GET /api/dashboard/coverage` |

### 인증 헤더
```
Authorization: Bearer <JWT_TOKEN>
```
모든 API 요청에 포함 (auth 제외).
```
