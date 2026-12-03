from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from librai_api.main import API_TITLE, API_VERSION, create_app

OPENAPI = (
    Path(__file__).resolve().parents[3]
    / "especificacoes/diogo-carvalho/arquitetura/contratos/openapi.yaml"
)


def test_healthz_responde_ok():
    resposta = TestClient(create_app()).get("/healthz")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_nenhuma_rota_do_contrato_ainda():
    caminhos = [getattr(rota, "path", "") for rota in create_app().routes]
    assert not [c for c in caminhos if c.startswith("/api/v1")]


def test_titulo_e_versao_seguem_o_contrato():
    info = yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))["info"]
    assert (API_TITLE, API_VERSION) == (info["title"], info["version"])
