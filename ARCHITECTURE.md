# Read Between the Lines — Architecture

System design reference for the translate pipeline, data layer, and operational concerns.

## Translate request (sequence)

```mermaid
sequenceDiagram
    participant U as Browser
    participant N as Next.js BFF
    participant F as FastAPI
    participant C as ClassifierAgent
    participant R as Retriever
    participant T as TranslatorAgent
    participant DB as PostgreSQL
    participant V as ChromaDB

    U->>N: POST /api/translate {input, mode}
    N->>F: POST /api/v1/translate
    F->>F: rate_limit_check (Redis)

    par Parallel pre-stream
        F->>C: classify(input, mode)
        C-->>F: ClassificationTelemetry
    and
        F->>R: retrieve(user_id, input)
        R->>V: vector query (user filter)
        V-->>R: profile + history chunks
        R-->>F: RetrievedContext
    end

    F-->>N: SSE event: telemetry
    N-->>U: SSE event: telemetry

    alt safety_flag = true
        F->>DB: persist (safety fallback text)
        F-->>N: SSE event: done
    else normal path
        loop token stream
            F->>T: translate_stream(...)
            T-->>F: token delta
            F-->>N: SSE event: token
            N-->>U: SSE event: token
        end
        F->>DB: persist translation
        F->>V: ingest_translation (input + output)
        F-->>N: SSE event: done
    end
```

## SSE event contract

Content-Type: `text/event-stream`

| Event | Payload | When |
|-------|---------|------|
| `telemetry` | `ClassificationTelemetry` JSON | After classify + retrieve complete, **before** first token |
| `token` | `{ "delta": string }` | Each translator token |
| `done` | `{ "translation_id": uuid }` | Stream finished (includes safety short-circuit) |
| `error` | `{ "message": string }` | Classifier/translator failure |

Example:

```
event: telemetry
data: {"primary_emotion":"anxiety","urgency":7,...}

event: token
data: {"delta":"They "}

event: done
data: {"translation_id":"550e8400-e29b-41d4-a716-446655440000"}
```

Headers: `Cache-Control: no-cache`, `X-Accel-Buffering: no`, optional rate-limit headers.

## Data model (ERD)

```mermaid
erDiagram
    users ||--o| relationship_profiles : has
    users ||--o{ translations : owns

    users {
        uuid id PK
        text external_id UK
        text email UK
        timestamptz created_at
        timestamptz updated_at
    }

    relationship_profiles {
        uuid user_id PK,FK
        text context_notes
        timestamptz updated_at
    }

    translations {
        uuid id PK
        uuid user_id FK
        text mode
        text input_text
        jsonb telemetry
        text output_text
        bool safety_flag
        timestamptz created_at
    }
```

## Rate limiting

- **Algorithm:** Fixed-window counter via Redis Lua (`INCR` + `EXPIRE`)
- **Key:** `rate:user:{uuid}` when user context is present, else `rate:ip:{ip}`
- **Defaults:** 5 requests / 60 seconds (configurable)
- **Fail-open:** If Redis is down, requests proceed (logged warning)
- **429 response:** JSON `rate_limit_exceeded` + `Retry-After` header
- **BFF:** Next.js `/api/translate` forwards 429 as JSON to the console UI

## Safety handling

1. **Classifier** sets `safety_flag=true` for threats, self-harm, abuse, hate, manipulation requests.
2. **Pipeline** skips translator token stream; returns safety fallback copy via `build_safety_fallback_message`.
3. **Persistence:** Translation row saved with `safety_flag=true`.
4. **RAG:** Safety-flagged content is **not** ingested into ChromaDB.
5. **Prompts:** Explicit stereotype-avoidance and no-harm instructions in classifier + translator v1.

## RAG namespace strategy

Single Chroma collection: `relationship_context`

| source_type | source_id | Lifecycle |
|-------------|-----------|-----------|
| `profile` | `profile:{user_id}` | Replaced on each profile save; empty notes delete chunks |
| `translation_input` | `{translation_id}` | Appended after successful translate |
| `translation_output` | `{translation_id}` | Appended after successful translate |

All queries filter by `user_id` metadata — strict per-user isolation.

Chunking: paragraph-aware, ~2000 chars. Embeddings: `gemini-embedding-001`.

## Design decisions

### Why SSE instead of WebSocket?

- Translate output is **server → client** only; no bidirectional channel needed.
- SSE works through HTTP/1.1 proxies and Next.js Route Handlers with simple `ReadableStream` passthrough.
- Browser `fetch` + stream parsing avoids WS auth and reconnect complexity.

### Why parallel classify + retrieve?

- Classifier and retriever are **independent** given `(user_id, input_text)`.
- `asyncio.gather` hides retrieve latency behind classify (typically saves 100–400ms TTFT).
- Telemetry SSE still arrives before tokens; retrieve completes before translator starts.

### Why gemini-2.5-flash for both agents?

| Agent | Model | Rationale |
|-------|-------|-----------|
| Classifier | `gemini-2.5-flash` | Structured JSON, fast, free-tier friendly |
| Translator | `gemini-2.5-flash` | Streaming quality with lower quota cost than Pro |

For paid tiers, set `TRANSLATOR_MODEL=gemini-2.5-pro` in `.env` for richer output.

### Why Next.js BFF?

- Avoids exposing backend URL and CORS complexity for SSE in the browser.
- Single origin for translate/profile/history routes; BFF proxies to FastAPI.
- Optional `X-User-Id` header scopes data per local user (default: `local-user`).

## Known limitations

- No cursor pagination on history (limit-only).
- Chroma is embedded per backend instance — scale-out requires shared vector store strategy.
- Eval harness hits live Gemini (not run in CI).
- No authentication — deploy behind a private network or add auth at the edge if needed.

## Future work

- Prompt v2 A/B via eval regression gates
- Translation feedback loop (thumbs up/down → eval fixtures)
- Shared Chroma / managed vector DB for multi-region
- i18n for console UI
