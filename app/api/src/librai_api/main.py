"""Aplicação FastAPI de composição.

As rotas de ``/api/v1`` chegam por fase, seguindo ``contratos/openapi.yaml``.
``/healthz`` é infraestrutura (healthcheck do contêiner) e fica fora do contrato.
"""

from fastapi import FastAPI

# Iguais a info.title e info.version do openapi.yaml; app/api/tests/test_app.py garante isso.
API_TITLE = "LibrAI API"
API_VERSION = "0.1.0"


def create_app() -> FastAPI:
    app = FastAPI(title=API_TITLE, version=API_VERSION)

    @app.get("/healthz", include_in_schema=False)
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
