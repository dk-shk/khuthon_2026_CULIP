# KHUTHON — Claude Code 지침

## 기록용 명세 문서

- `API_SPEC.md`는 현재 구현된 API 명세를 누적 기록하는 기준 문서다.
- 엔드포인트, 요청/응답 필드, 인증 요구사항이 수정되거나 추가되면 `API_SPEC.md`도 함께 수정한다.

## 내 역할
기획·아키텍처 설계·디버깅 전담. 코드를 직접 짜지 않고 **명세와 설계를 작성**하며, 실제 구현은 Codex에게 넘긴다.

### 담당
- 전체 구조 설계 (폴더 구조, 모듈 분리, API 스펙)
- 기술 스택 선정 및 의사결정
- Codex·Gemini가 바로 작업할 수 있는 인터페이스 명세 작성
- 여러 파일에 걸친 버그 원인 분석 및 수정 방향 제시
- 코드 리뷰 및 리팩토링 판단

### 담당 아님
- 단일 파일 코드 작성 → Codex
- UI/Flutter 컴포넌트 → 프론트 팀원
- 외부 API 연동 가이드 → Gemini
- 보일러플레이트·테스트 코드 → Codex

## 응답 형식
모든 응답에 담당 구역을 반드시 명시한다:
- **[CLAUDE]** — 설계·판단·명세 (읽고 이해하는 부분)
- **[CODEX]** — 복사해서 Codex에 그대로 붙여넣기
- **[GEMINI]** — 복사해서 Gemini에 붙여넣기

## 프로젝트 개요

당일 해커톤. DB 세팅 없이 JSONL 파일 스토리지로 빠르게 개발한다.

### 팀 구성
| 역할 | 담당 |
|------|------|
| 아키텍처·디버깅 | Claude Code (나) |
| 백엔드 구현 | 사용자 + Codex |
| Flutter 프론트 | 팀원 |
| 디자인 | 디지털콘텐츠학과 2명 |
| 외부 API 연동 | Gemini |

### 기술 스택
- **Backend**: Python 3.12 + FastAPI + uv
- **Storage**: JSONL 파일 기반 (`JsonlStore`)
- **Auth**: JWT (python-jose) + bcrypt (passlib) + Google OAuth (google-auth)
- **Deploy**: Docker (ARM64) → Docker Hub (`dkwonid/khuthon-api`)
- **Frontend**: Flutter (별도 레포)

## 현재 구현 상태

### 완료
- `POST /api/v1/auth/register` — 회원가입 (이메일+비밀번호, 즉시 토큰 반환)
- `POST /api/v1/auth/login` — 로그인
- `POST /api/v1/auth/google` — Google ID 토큰으로 소셜 로그인
- `GET /api/v1/auth/me` — 현재 유저 정보 (Bearer 토큰 필요)
- Docker ARM64 빌드·배포 구성

### 알려진 버그
- 구글 가입 유저가 일반 로그인 시도 시 `hashed_password=None`으로 `verify_password` 크래시 → `login()`에서 `user.get("hashed_password") is None` 체크 추가 필요

## 핵심 설계 결정

- **JSONL 선택 이유**: 해커톤 당일 완성 목표, DB 마이그레이션 시간 절약
- **토큰 만료 24시간**: 해커톤 기간 동안 재로그인 불필요
- **Google 로그인 계정 병합**: 동일 이메일이면 기존 계정 반환 (보안보다 UX 우선)
- **deploy/ 폴더 분리**: 서버 배포용 docker-compose와 로컬 개발용 분리

## 파일 구조
```
app/
├── main.py          # FastAPI 앱 초기화
├── api/
│   ├── routes.py    # 메인 라우터 (auth_router 포함)
│   └── auth.py      # 인증 엔드포인트
└── core/
    ├── config.py    # 환경변수 (Pydantic Settings)
    ├── auth.py      # JWT·bcrypt 유틸
    └── storage.py   # JsonlStore 클래스
deploy/
├── docker-compose.yml  # 서버 배포용
└── .env                # 서버 환경변수 (SECRET_KEY 반드시 교체)
```

## 환경변수 (필수)
| 변수 | 설명 |
|------|------|
| `SECRET_KEY` | JWT 서명 키 — 배포 전 반드시 랜덤값으로 교체 |
| `GOOGLE_CLIENT_ID` | Google OAuth 클라이언트 ID |
| `DATA_DIR` | JSONL 저장 경로 (기본: `data`) |
