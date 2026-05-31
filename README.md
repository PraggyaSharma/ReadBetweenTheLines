# Read Between the Lines

> **Decode what they meant — not who they are.**

AI-powered communication-style analyzer for relationship messages. Two modes — **Deep Read** and **Quick Read** — decode *how* someone writes, never *who* they are.

<!-- Demo GIF placeholder: add docs/demo.gif when available -->
<!-- ![Read Between the Lines demo](docs/demo.gif) -->

## Hosting

See **[HOSTING.md](./HOSTING.md)** for step-by-step deploy to Render, Vercel + Fly.io, or Docker on a VPS.

## Architecture

See **[ARCHITECTURE.md](./ARCHITECTURE.md)** for sequence diagrams, SSE contract, data model, rate limiting, RAG strategy, and design decisions.

## Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 15, React 19, Tailwind CSS 4, Framer Motion |
| BFF | Next.js Route Handlers (SSE proxy, profile/history) |
| Backend | FastAPI, Python 3.12, async SQLAlchemy |
| Database | PostgreSQL 16 |
| Cache / rate limit | Redis 7 |
| Vector store | ChromaDB (`relationship_context` collection) |
| LLM | Google Gemini — `gemini-2.5-flash` (classifier + translator) |
| Evals | Offline harness in `/evals` |

## Pipeline (ASCII)

```
User message + mode
        │
        ├──────────────────────┐
        ▼                      ▼
  ClassifierAgent          Retriever (RAG)
  gemini-2.5-flash              profile + history chunks
        │                      │
        └──────────┬───────────┘
                   ▼
            telemetry SSE event
                   │
                   ▼
            TranslatorAgent stream
            gemini-2.5-flash (mode prompt)
                   │
         token │ token │ … │ done
                   │
                   ▼
         persist translation + RAG ingest
```

## Quick start

### Docker (recommended)

```bash
cp .env.example .env
# Fill GEMINI_API_KEY in .env

docker compose up --build          # dev (hot reload volumes)
# or
docker compose -f docker-compose.prod.yml run --rm migrate
docker compose -f docker-compose.prod.yml up --build
```

Open **http://localhost:3000** · API docs **http://localhost:8000/docs**

### Homebrew (no Docker)

```bash
make infra-brew
make migrate-local
make dev-brew
```

### Required environment variables

| Variable | Purpose |
|----------|---------|
| `GEMINI_API_KEY` | Classifier, translator, embeddings |
| `DATABASE_URL` | PostgreSQL async connection |
| `REDIS_URL` | Rate limiter |
| `NEXT_PUBLIC_API_URL` | Frontend → backend (BFF uses `API_URL` server-side) |

Optional: send `X-User-Id: my-id` to scope data to a specific local user (defaults to `local-user`).

See [`.env.example`](./.env.example) for the full list.

## Modes

| Mode | Best for | Example input |
|------|----------|---------------|
| **Deep Read** | Indirect, layered, emotionally coded messages | *"It's fine, go ahead"* |
| **Quick Read** | Short, direct, low-context replies | *"k"*, *"busy"* |

**Inclusivity:** Modes reflect **communication style**, not gender. Prompts explicitly forbid stereotype- and gender-based inference.

## Eval results

Offline classifier eval (`python evals/run_eval.py`) — placeholder for your latest run:

| Metric | Target | Latest |
|--------|--------|--------|
| Classifier pass rate | ≥ 80% | _run eval locally_ |
| Safety recall | 100% on abusive fixtures | _run eval locally_ |
| Avg classifier latency | — | _see `evals/results/latest.json`_ |

Details: [`evals/README.md`](./evals/README.md)

## API docs

Interactive OpenAPI: **http://localhost:8000/docs**

Key routes:

- `POST /api/v1/translate` — SSE stream (rate limited)
- `GET /api/v1/profile` · `PUT /api/v1/profile`
- `GET /api/v1/history?limit=20`
- `GET /api/v1/me`
- `GET /api/v1/health`

## Project structure

```
hesaidsshesaid/
├── backend/           # FastAPI app, agents, RAG, Alembic
├── frontend/          # Next.js console + BFF routes
├── prompts/           # Versioned LLM prompts (v1)
├── evals/             # Offline eval harness
├── docker-compose.yml
├── docker-compose.prod.yml
├── ARCHITECTURE.md
├── DEPLOY.md
└── Makefile
```

## Resume bullets

- Built a **multi-agent FastAPI pipeline** with parallel classify + RAG retrieve, **SSE token streaming**, Redis rate limiting, and Next.js BFF.
- Designed **inclusive communication-style modes** (Deep Read / Quick Read) with safety guardrails, offline eval harness (40 fixtures), and ChromaDB per-user context.
- Shipped full-stack product: profile notes → RAG ingest, translation history, Docker prod compose, and CI with mocked LLM tests (no API keys in CI).

## License

MIT
