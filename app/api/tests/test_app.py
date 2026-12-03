import os
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from librai_api.config import CAMINHO_BANCO_PADRAO, caminho_banco
from librai_api.db import SCHEMA_VERSION
from librai_api.main import API_TITLE, API_VERSION, create_app

OPENAPI = (
    Path(__file__).resolve().parents[3]
    / "especificacoes/diogo-carvalho/arquitetura/contratos/openapi.yaml"
)


def _versao(caminho):
    with closing(sqlite3.connect(caminho)) as conn:
        return conn.execute("PRAGMA user_version").fetchone()[0]


def test_healthz_responde_ok(tmp_path):
    with TestClient(create_app(tmp_path / "x.db")) as cliente:
        resposta = cliente.get("/healthz")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_nenhuma_rota_do_contrato_ainda():
    caminhos = [getattr(rota, "path", "") for rota in create_app().routes]
    assert not [c for c in caminhos if c.startswith("/api/v1")]


def test_titulo_e_versao_seguem_o_contrato():
    info = yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))["info"]
    assert (API_TITLE, API_VERSION) == (info["title"], info["version"])


def test_startup_cria_o_banco_na_versao_atual(tmp_path):
    caminho = tmp_path / "x.db"
    with TestClient(create_app(caminho)):
        pass
    assert _versao(caminho) == SCHEMA_VERSION


def test_segunda_subida_nao_recria_o_schema(tmp_path):
    caminho = tmp_path / "x.db"
    consulta = "SELECT type, name, sql FROM sqlite_master ORDER BY name"
    with TestClient(create_app(caminho)):
        pass
    with closing(sqlite3.connect(caminho)) as conn:
        antes = conn.execute(consulta).fetchall()
    with TestClient(create_app(caminho)) as cliente:
        assert cliente.get("/healthz").status_code == 200
    with closing(sqlite3.connect(caminho)) as conn:
        assert conn.execute(consulta).fetchall() == antes


def test_startup_falha_se_o_banco_nao_pode_ser_criado(tmp_path):
    app = create_app(tmp_path / "nao-existe" / "x.db")
    with pytest.raises(sqlite3.OperationalError, match="unable to open"):
        with TestClient(app):
            pass


def test_startup_le_o_caminho_do_ambiente_ao_subir(tmp_path, monkeypatch):
    app = create_app()  # criada antes de o ambiente apontar para o banco
    caminho = tmp_path / "env.db"
    monkeypatch.setenv("LIBRAI_DB_PATH", str(caminho))
    with TestClient(app):
        pass
    assert _versao(caminho) == SCHEMA_VERSION


def test_caminho_padrao_do_banco(monkeypatch):
    monkeypatch.delenv("LIBRAI_DB_PATH", raising=False)
    assert caminho_banco() == CAMINHO_BANCO_PADRAO
    monkeypatch.setenv("LIBRAI_DB_PATH", "  ")
    assert caminho_banco() == CAMINHO_BANCO_PADRAO


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="root ignora chmod")
def test_startup_falha_em_diretorio_sem_permissao_de_escrita(tmp_path):
    diretorio = tmp_path / "somente-leitura"
    diretorio.mkdir()
    diretorio.chmod(0o500)
    try:
        with pytest.raises(sqlite3.OperationalError):
            with TestClient(create_app(diretorio / "x.db")):
                pass
    finally:
        diretorio.chmod(0o700)
