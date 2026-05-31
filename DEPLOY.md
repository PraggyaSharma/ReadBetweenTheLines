# Deployment Guide

Production deployment options for Read Between the Lines. No application logic changes required — configure env vars and run migrations before traffic.

## Pre-deploy checklist

- [ ] PostgreSQL 16+ provisioned
- [ ] Redis 7+ provisioned
- [ ] Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)
- [ ] Domain + HTTPS for frontend and backend
- [ ] Persistent volume or object store plan for Chroma (`CHROMA_PERSIST_DIR`)
- [ ] Network access controls if the app should not be public (no built-in auth)

## Environment variables

### Backend (required)

| Variable | Example |
|----------|---------|
| `DATABASE_URL` | `postgresql+asyncpg://user:pass@host:5432/hesaidsshesaid` |
| `REDIS_URL` | `redis://:pass@host:6379/0` |
| `GEMINI_API_KEY` | `AQ...` or `AIza...` |
| `CORS_ORIGINS` | `https://app.yourdomain.com` |
| `CHROMA_PERSIST_DIR` | `/data/chroma` |
| `TRUST_PROXY` | `true` (behind load balancer) |

### Frontend / BFF (required)

| Variable | Example |
|----------|---------|
| `NEXT_PUBLIC_API_URL` | Public backend URL **or** internal URL if same VPC |
| `API_URL` | Internal backend URL for BFF server-side calls |

### Optional tuning

| Variable | Default |
|----------|---------|
| `RATE_LIMIT_REQUESTS` | `5` |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` |
| `CLASSIFIER_MODEL` | `gemini-2.5-flash` |
| `TRANSLATOR_MODEL` | `gemini-2.5-flash` |

---

## Option A — Railway / Render (monorepo friendly)

Good for portfolio demos with managed Postgres + Redis.

### Backend service

1. Create service from repo; **Dockerfile path:** `backend/Dockerfile`, **context:** repository root.
2. Attach PostgreSQL and Redis plugins (or external URLs).
3. Set backend env vars from checklist.
4. Run migration one-off:
   ```bash
   alembic upgrade head
   ```
   (Railway/Render one-off job using same image + `DATABASE_URL`.)
5. Expose port `8000`; note public URL.

### Frontend service

1. Create service; **Dockerfile path:** `frontend/Dockerfile`, **context:** repository root.
2. Set `API_URL=https://<backend-host>` + `NEXT_PUBLIC_API_URL=https://<backend-host>`.
3. Expose port `3000`.

### Chroma persistence

Mount a volume at `/data/chroma` on the backend service, or accept ephemeral vectors (profile/history RAG resets on redeploy).

---

## Option B — Vercel (frontend) + Fly.io (backend)

### Fly.io backend

```bash
fly launch --dockerfile backend/Dockerfile --name hesaidsshesaid-api
fly postgres create
fly redis create   # or Upstash Redis
fly secrets set GEMINI_API_KEY=...
fly deploy
```

Ensure Dockerfile build context is repo root (includes `prompts/`).

Run migrations via `fly ssh console` → `alembic upgrade head`.

### Vercel frontend

1. Import repo; set **Root Directory** to `frontend`.
2. Framework preset: Next.js.
3. Env vars: `API_URL=https://hesaidsshesaid-api.fly.dev`, `NEXT_PUBLIC_API_URL=https://hesaidsshesaid-api.fly.dev`.
4. Deploy.

Vercel Route Handlers (`/api/translate`, `/api/profile`, `/api/history`) proxy to Fly backend.

---

## Docker Compose (self-hosted)

```bash
cp .env.example .env
# Set POSTGRES_PASSWORD, GEMINI_API_KEY

docker compose -f docker-compose.prod.yml run --rm migrate
docker compose -f docker-compose.prod.yml up -d --build
```

Frontend: `http://localhost:3000` (or `FRONTEND_PORT`).

For production HTTPS, place **Caddy**, **nginx**, or a cloud load balancer in front with TLS termination. Set `TRUST_PROXY=true` on backend.

---

## Post-deploy verification

```bash
curl https://api.yourdomain.com/api/v1/health
# postgres ok, redis ok

# Browser → /console → analyze message → SSE streams
# Profile save → history entry after translate
```

Run offline evals locally (not in CI):

```bash
export GEMINI_API_KEY=...
python evals/run_eval.py
```

---

## CI (no secrets)

GitHub Actions runs:

- Backend: `ruff check`, `pytest` (mocked agents)
- Frontend: `tsc --noEmit`, `next build`

See [`.github/workflows/ci.yml`](./.github/workflows/ci.yml).
