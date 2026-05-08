# KHUTHON

FastAPI + JSONL backend for hackathon-speed development.

## Development

Install dependencies:

```powershell
python -m pip install -e .
```

Run the API:

```powershell
python -m uvicorn app.main:app --reload
```

Check the app:

- `GET /health`
- `GET /api/v1/health/storage`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/google`
- `POST /api/v1/auth/google-login`
- `GET /api/v1/auth/me`
- `GET /api/v1/items`
- `POST /api/v1/items`

## Docker

Local Docker test:

```powershell
docker compose up --build
```

ARM64 Docker Hub build and push:

```powershell
docker buildx create --use
docker buildx build --platform linux/arm64 -t dkwonid/khuthon-api:latest --push .
```

If your local machine is Windows x86_64, ARM64 builds can be slow. For local testing,
prefer `docker compose up --build`, then use `docker buildx build` only when pushing.
