# syntax=docker/dockerfile:1
# Imagem da API (FastAPI + módulos). Build context: raiz do repositório.

FROM ghcr.io/astral-sh/uv:0.11.11 AS uv

FROM python:3.12-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /src
# Só o necessário para resolver o workspace e instalar a API; nada de especificacoes/ nem app/web.
COPY pyproject.toml uv.lock ./
COPY modulos/captura/pyproject.toml modulos/captura/pyproject.toml
COPY modulos/captura/src modulos/captura/src
COPY modulos/tutor/pyproject.toml modulos/tutor/pyproject.toml
COPY modulos/tutor/src modulos/tutor/src
COPY modulos/catalogo/pyproject.toml modulos/catalogo/pyproject.toml
COPY modulos/catalogo/src modulos/catalogo/src
COPY modulos/progresso/pyproject.toml modulos/progresso/pyproject.toml
COPY modulos/progresso/src modulos/progresso/src
COPY app/api/pyproject.toml app/api/pyproject.toml
COPY app/api/src app/api/src
# --no-editable: os pacotes vão para o venv como wheels; o runtime não precisa do código-fonte.
RUN uv sync --frozen --no-dev --no-editable --package librai-api

FROM python:3.12-slim AS runtime
RUN groupadd --system --gid 10001 librai \
 && useradd --system --uid 10001 --gid librai --no-create-home --shell /usr/sbin/nologin librai \
 && mkdir -p /data \
 && chown librai:librai /data
COPY --from=build /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" \
    LIBRAI_DB_PATH=/data/librai.db \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
USER librai
VOLUME ["/data"]
EXPOSE 8000
# Sem curl na imagem: o healthcheck usa o próprio Python.
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"]
CMD ["uvicorn", "librai_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
