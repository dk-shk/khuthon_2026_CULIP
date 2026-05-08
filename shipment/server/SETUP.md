# 서버 배포 가이드

## 필요한 파일 (이 폴더 안에 전부 있어야 함)

```
(이 폴더)/
├── docker-compose.yml   ← 동봉됨
├── .env                 ← 동봉됨 (SECRET_KEY 반드시 교체)
└── vertex_key.json      ← 별도 전달 (직접 이 폴더에 복사)
```

---

## 1단계 — SECRET_KEY 교체

`.env` 파일 열어서 아래 줄 교체:

```
SECRET_KEY=change-this-secret-key-before-server-run
```

→ 아래 명령어로 랜덤값 생성해서 넣기:

```bash
openssl rand -hex 32
```

---

## 2단계 — vertex_key.json 배치

서비스 계정 JSON 파일을 이 폴더에 `vertex_key.json` 이름으로 복사.

```bash
cp /path/to/gen-lang-client-XXXX.json ./vertex_key.json
```

---

## 3단계 — 서버 실행

```bash
docker compose pull
docker compose up -d
```

실행 확인:

```bash
curl http://localhost:8000/health
# → {"status":"ok"}
```

---

## 업데이트 방법

```bash
docker compose pull && docker compose up -d
```

---

## 포트

| 용도 | 포트 |
|------|------|
| API 서버 | 8000 |
| Swagger UI | http://서버IP:8000/docs |

---

## 데이터 저장 위치

`./data/` 폴더에 JSONL 파일로 자동 저장됨. 서버 재시작해도 유지.

```
data/
├── users.jsonl
├── cultural_items.jsonl
├── briefings.jsonl
├── applications.jsonl
├── youtube_profiles.jsonl
├── ad_performances.jsonl
└── fact_checks.jsonl
```
