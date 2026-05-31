# syntax=docker/dockerfile:1

FROM python:3.12-slim AS builder

WORKDIR /build

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN pip install uv

COPY backend/pyproject.toml /build/backend/
COPY backend/app /build/backend/app/
WORKDIR /build/backend
RUN uv pip install --system .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CLASSIFIER_PROMPT_PATH=/prompts/classifier/v1.txt \
    TRANSLATOR_SUBTEXT_LENS_PROMPT_PATH=/prompts/translator/subtext_lens/v1.txt \
    TRANSLATOR_BREVITY_BRIDGE_PROMPT_PATH=/prompts/translator/brevity_bridge/v1.txt \
    CHROMA_PERSIST_DIR=/data/chroma

RUN groupadd --system --gid 10001 appgroup \
    && useradd --system --uid 10001 --gid appgroup --create-home appuser

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini .
COPY backend/scripts/start.sh ./scripts/start.sh
COPY prompts /prompts

RUN mkdir -p /data/chroma && chown -R appuser:appgroup /app /data \
    && chmod +x /app/scripts/start.sh

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')" || exit 1

CMD ["/app/scripts/start.sh"]
