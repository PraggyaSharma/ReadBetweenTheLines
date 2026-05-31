# Hosting — Read Between the Lines

Fastest path: **Render** (full stack) or **Vercel** (frontend) + **Render/Fly** (backend).

---

## Before you deploy

1. Push this project to **GitHub** (private or public).
2. Have a **Gemini API key** ([Google AI Studio](https://aistudio.google.com/apikey)).
3. Optional: **OpenRouter** key if you prefer OpenRouter for LLM calls.

Production build was verified locally (`npm run build`, Dockerfiles ready). Migrations run automatically on backend startup.

---

## Option A — Render (recommended, one dashboard)

Hosts Postgres, Redis, FastAPI backend, and Next.js frontend.

### Steps

1. Go to [render.com](https://render.com) → **New** → **Blueprint**.
2. Connect your GitHub repo.
3. Render detects `render.yaml` and creates 4 resources:
   - `rbtl-db` (Postgres)
   - `rbtl-redis`
   - `rbtl-api` (backend)
   - `rbtl-web` (frontend)
4. When prompted, set **secret** env vars on **`rbtl-api`**:
   - `GEMINI_API_KEY` = your key
   - `CORS_ORIGINS` = your frontend URL (see step 5)
   - Optional: `OPENROUTER_API_KEY`, `LLM_PROVIDER=openrouter`
5. Wait for **`rbtl-web`** to deploy. Copy its URL, e.g.  
   `https://rbtl-web.onrender.com`
6. On **`rbtl-api`** → Environment → set:
   ```
   CORS_ORIGINS=https://rbtl-web.onrender.com
   ```
   Redeploy the API service.
7. Open the frontend URL → `/console` → run a test message.

### Notes

- Free tier services **spin down** after inactivity (~50s cold start).
- `RAG_ENABLED=false` by default (no embedding quota burn). Set `true` + embedding keys if you want profile context.
- Chroma uses `/tmp/chroma` on Render free tier (ephemeral). Fine with RAG off.

### Verify

```bash
curl https://rbtl-api.onrender.com/api/v1/health
# expect postgres + redis ok
```

---

## Option B — Vercel (frontend) + Fly.io (backend)

Good if you want Vercel’s Next.js CDN for the UI.

### Backend on Fly.io

```bash
# Install: brew install flyctl
fly auth login
fly launch --no-deploy   # uses fly.toml in repo root
fly postgres create
fly postgres attach --app read-between-the-lines-api
fly redis create         # or use Upstash and set REDIS_URL
fly secrets set GEMINI_API_KEY=your-key
fly secrets set CORS_ORIGINS=https://YOUR-VERCEL-APP.vercel.app
fly secrets set DATABASE_URL=postgresql+asyncpg://...  # if not auto-attached
fly secrets set REDIS_URL=redis://...
fly deploy
```

Check: `curl https://read-between-the-lines-api.fly.dev/api/v1/health`

### Frontend on Vercel

1. [vercel.com](https://vercel.com) → **Add New Project** → import GitHub repo.
2. **Root Directory:** `frontend`
3. Framework: **Next.js** (auto-detected)
4. Environment variables:

   | Name | Value |
   |------|--------|
   | `API_URL` | `https://read-between-the-lines-api.fly.dev` |
   | `NEXT_PUBLIC_API_URL` | same as `API_URL` |

5. Deploy → open `https://your-app.vercel.app/console`

---

## Option C — Docker on a VPS

For a single server (DigitalOcean, Hetzner, etc.):

```bash
cp .env.example .env
# Set POSTGRES_PASSWORD, GEMINI_API_KEY, CORS_ORIGINS=https://your-domain.com

docker compose -f docker-compose.prod.yml run --rm migrate
docker compose -f docker-compose.prod.yml up -d --build
```

Put **Caddy** or **nginx** in front for HTTPS. Set `TRUST_PROXY=true` on the backend.

---

## Environment cheat sheet

| Variable | Backend | Frontend | Notes |
|----------|---------|----------|-------|
| `GEMINI_API_KEY` | ✅ | — | Required for Gemini LLM |
| `LLM_PROVIDER` | ✅ | — | `gemini` or `openrouter` |
| `RAG_ENABLED` | ✅ | — | `false` saves quota |
| `CORS_ORIGINS` | ✅ | — | Frontend URL, no trailing slash |
| `API_URL` | — | ✅ | Backend URL (BFF proxy) |
| `NEXT_PUBLIC_API_URL` | — | ✅ | Same as API_URL if needed |

---

## Security reminder

There is **no login**. Anyone with the URL can use the app and share the same data bucket unless you add auth later. Rate limiting (Redis) is the only abuse guard. Do not expose production without understanding this.

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| CORS error in browser | Set `CORS_ORIGINS` to exact frontend URL on backend |
| 503 on translate | Check `GEMINI_API_KEY` / quota on backend logs |
| SSE timeout on Vercel | Upgrade plan or use Render Docker for frontend |
| Cold start slow | Normal on Render/Fly free tier |
| DB connection error | Ensure `DATABASE_URL` uses async driver (auto-normalized from `postgres://`) |

See also [DEPLOY.md](./DEPLOY.md) for architecture notes.
