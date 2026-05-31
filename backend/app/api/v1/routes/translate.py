from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.agents.classifier import ClassifierAgent
from app.agents.translator import TranslatorAgent
from app.api.v1.routes.profile import get_embedder, get_vector_store
from app.dependencies import UserContext, get_current_user
from app.llm_guard import ensure_llm_configured
from app.middleware.rate_limit import rate_limit_check
from app.rag.embedder import EmbedderProtocol
from app.rag.retriever import Retriever
from app.rag.vector_store import VectorStore
from app.schemas.translate import TranslateRequest
from app.services.translate_pipeline import format_sse, run_translate_pipeline

router = APIRouter()


def get_classifier() -> ClassifierAgent:
    ensure_llm_configured()
    return ClassifierAgent()


def get_retriever() -> Retriever:
    return Retriever()


def get_translator() -> TranslatorAgent:
    ensure_llm_configured()
    return TranslatorAgent()


@router.post(
    "/translate",
    tags=["translate"],
    summary="Stream a translation analysis",
    description="""
Stream translation analysis as Server-Sent Events (SSE).

**Example (local):**
```bash
curl -N -X POST http://localhost:8000/api/v1/translate \\
  -H "Content-Type: application/json" \\
  -d '{"input_text":"It'\\''s fine, go ahead","mode":"subtext_lens"}'
```

**SSE events:** `telemetry` → `token`* → `done` (or `error`)
""",
)
async def translate(
    request: Request,
    body: TranslateRequest,
    user: UserContext = Depends(get_current_user),
    _: None = Depends(rate_limit_check),
    classifier: ClassifierAgent = Depends(get_classifier),
    retriever: Retriever = Depends(get_retriever),
    translator: TranslatorAgent = Depends(get_translator),
    embedder: EmbedderProtocol | None = Depends(get_embedder),
    vector_store: VectorStore | None = Depends(get_vector_store),
) -> StreamingResponse:
    async def event_generator() -> AsyncGenerator[str, None]:
        async for message in run_translate_pipeline(
            user_id=user.user_id,
            request=body,
            classifier=classifier,
            retriever=retriever,
            translator=translator,
            embedder=embedder,
            vector_store=vector_store,
        ):
            yield format_sse(message)

    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    rate_limit_headers = getattr(request.state, "rate_limit_headers", None)
    if rate_limit_headers:
        headers.update(rate_limit_headers)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=headers,
    )
