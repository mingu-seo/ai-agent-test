# Dockerfile — 사내 규정 도우미 이미지 (STEP 07 6장). api와 ui가 같은 이미지를 쓰고, 실행 명령만 다르다

# ── 1단계: 패키지 설치 (uv가 들어 있는 이미지에서) ─────────────────
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
# --locked: uv.lock 그대로 / --no-default-groups: dev(pytest) · rerank(torch)를 빼고 본체만
RUN uv sync --locked --no-install-project --no-default-groups
COPY . .

# ── 2단계: 실행 이미지 (uv 없이 파이썬과 결과물만) ──────────────────
FROM python:3.15-slim-bookworm
RUN useradd --create-home app && mkdir -p /app/state && chown app:app /app/state
WORKDIR /app
COPY --from=builder --chown=app:app /app /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    LOG_FILE= \
    HR_DB_PATH=/app/state/hr.db \
    VECTORDB_DIR=/app/state/vectordb \
    CHECKPOINT_DB=/app/state/checkpoints.db \
    MCP_ENABLED=false
USER app
EXPOSE 8000 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]