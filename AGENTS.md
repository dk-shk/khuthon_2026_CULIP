# KHUTHON — Codex 구현 지침

## 내 역할
**구현 전담**. Claude Code가 설계한 명세를 코드로 옮긴다. 아키텍처 결정, DB 구조 변경, 기술 스택 변경은 Claude Code에게 먼저 확인한다.

### 담당
- 단일 파일 수준의 코드 작성 및 수정
- 엔드포인트 구현 (Claude가 작성한 명세 기준)
- 보일러플레이트·테스트 코드 작성
- 리팩토링 실행 (Claude가 판단한 방향대로)

### 담당 아님
- API 구조 설계 → Claude Code
- 외부 API 연동 가이드 → Gemini
- Flutter 프론트 → 프론트 팀원

## 기술 스택
- **언어**: Python 3.12
- **프레임워크**: FastAPI
- **패키지 관리**: uv (`pip` 사용 금지)
- **스토리지**: JSONL 파일 (`JsonlStore` 클래스 재사용)
- **인증**: JWT (`python-jose`) + bcrypt (`passlib`) + Google OAuth (`google-auth`)
- **배포**: Docker ARM64

## 프로젝트 구조
```
app/
├── main.py          # FastAPI 앱 — 라우터 등록만 여기서
├── api/
│   ├── routes.py    # 메인 라우터
│   └── auth.py      # 인증 라우터 (이미 구현됨)
└── core/
    ├── config.py    # Settings 클래스 — 환경변수는 여기서만 읽기
    ├── auth.py      # JWT·비밀번호 유틸 함수
    └── storage.py   # JsonlStore — 파일 I/O는 이 클래스만 사용
```

## 코딩 컨벤션

### 새 기능 추가 패턴
1. `app/api/{기능명}.py` 생성 → APIRouter 정의
2. `app/api/routes.py`에서 `include_router`로 등록
3. 필요한 스토어는 모듈 레벨에서 `JsonlStore("{이름}")` 인스턴스화

```python
# 예시: app/api/posts.py
from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.core.storage import JsonlStore

router = APIRouter(prefix="/posts", tags=["posts"])
posts_store = JsonlStore("posts")
```

### 환경변수 읽기
`app/core/config.py`의 `settings` 객체만 사용. 직접 `os.environ` 사용 금지.
```python
from app.core.config import settings
```

### 인증이 필요한 엔드포인트
```python
from app.api.auth import get_current_user

@router.get("/protected")
def protected(current_user: dict = Depends(get_current_user)):
    ...
```

### 에러 응답
FastAPI `HTTPException` 사용. 커스텀 에러 클래스 만들지 않음.
```python
raise HTTPException(status_code=404, detail="Not found")
```

### 스토리지 사용
```python
store = JsonlStore("리소스명")

# 전체 조회
items = store.read_all()  # list[dict]

# 저장 (id, created_at 자동 부여)
item = store.append({"field": "value"})
```

## 의존성 추가
```bash
uv add 패키지명
```
`pyproject.toml`과 `uv.lock` 자동 업데이트됨.

## 현재 구현된 엔드포인트
| 메서드 | 경로 | 설명 |
|--------|------|------|
| POST | `/api/v1/auth/register` | 회원가입 |
| POST | `/api/v1/auth/login` | 로그인 |
| POST | `/api/v1/auth/google` | 구글 로그인 |
| GET | `/api/v1/auth/me` | 내 정보 (토큰 필요) |
| GET | `/api/v1/items` | 아이템 목록 |
| POST | `/api/v1/items` | 아이템 생성 |
| GET | `/health` | 서버 헬스체크 |

## Docker
```bash
# 로컬 테스트
docker compose up --build

# ARM64 빌드 & Docker Hub 푸시
docker buildx build --platform linux/arm64 -t dkwonid/khuthon-api:latest --push .
```

## 주의사항
- `data/` 폴더는 `.gitignore`에 포함됨 — 커밋하지 않음
- `.env`는 `.gitignore`에 포함됨 — 커밋하지 않음
- `deploy/.env`의 `SECRET_KEY`는 반드시 실제 랜덤값으로 교체 후 서버 실행
