"""Aplicação FastAPI de composição.

As rotas de ``/api/v1`` chegam por fase, seguindo ``contratos/openapi.yaml``.
``/healthz`` é infraestrutura (healthcheck do contêiner) e fica fora do contrato.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI

from librai_api.config import caminho_banco as caminho_banco_do_ambiente
from librai_api.db import aplicar_schema, conectar

# Iguais a info.title e info.version do openapi.yaml; app/api/tests/test_app.py garante isso.
API_TITLE = "LibrAI API"
API_VERSION = "0.1.0"


def create_app(caminho_banco: Path | None = None) -> FastAPI:
    """Cria a app. Sem ``caminho_banco``, o caminho vem do ambiente no startup, não no import."""

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        # Erro aqui propaga e o servidor não sobe: nunca "saudável" sem banco.
        # A conexão não fica aberta; o acesso por requisição chega com os repositórios.
        with closing(conectar(caminho_banco or caminho_banco_do_ambiente())) as conn:
            aplicar_schema(conn)
        yield

    app = FastAPI(title=API_TITLE, version=API_VERSION, lifespan=lifespan)

    @app.get("/healthz", include_in_schema=False)
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
