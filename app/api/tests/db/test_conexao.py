"""AC-2: conexão configurada (ADR-0005) e schema idempotente."""

import multiprocessing
import sqlite3
from contextlib import closing

import pytest
from fabricas_db import aplicar_schema_em_processo

import librai_api.db.conexao as conexao
from librai_api.db import SCHEMA_VERSION, aplicar_schema, conectar

TABELAS = {
    "user_account",
    "login_throttle",
    "consent",
    "class_group",
    "class_enrollment",
    "sign",
    "reference_media",
    "practice_session",
    "attempt",
    "sign_outcome",
    "content_report",
}
INDICES = {
    "ux_consent_active",
    "ix_sign_published_order",
    "ux_session_one_active",
    "ux_report_one_open",
}


def _nomes(conn, tipo):
    linhas = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = ? AND name NOT LIKE 'sqlite_%'", (tipo,)
    )
    return {linha["name"] for linha in linhas}


def _versao(conn):
    return conn.execute("PRAGMA user_version").fetchone()[0]


def test_pragmas_da_conexao(tmp_path):
    with closing(conectar(tmp_path / "x.db")) as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000


def test_conexao_sem_wal_falha():
    # ":memory:" não aceita WAL; o SQLite mantém outro modo sem erro, e conectar precisa acusar.
    with pytest.raises(RuntimeError, match="WAL"):
        conectar(":memory:")


def test_schema_cria_tabelas_e_indices(tmp_path):
    with closing(conectar(tmp_path / "x.db")) as conn:
        assert aplicar_schema(conn) == SCHEMA_VERSION
        assert _nomes(conn, "table") == TABELAS
        assert INDICES <= _nomes(conn, "index")
        assert _versao(conn) == SCHEMA_VERSION


def test_aplicar_duas_vezes_nao_muda_nada(tmp_path):
    caminho = tmp_path / "x.db"
    consulta = "SELECT type, name, sql FROM sqlite_master ORDER BY name"
    with closing(conectar(caminho)) as conn:
        aplicar_schema(conn)
        antes = [tuple(x) for x in conn.execute(consulta)]
    with closing(conectar(caminho)) as conn:
        assert aplicar_schema(conn) == SCHEMA_VERSION
        assert not conn.in_transaction
        assert [tuple(x) for x in conn.execute(consulta)] == antes


def test_varios_processos_abrindo_banco_novo_ao_mesmo_tempo(tmp_path):
    caminho = str(tmp_path / "x.db")
    contexto = multiprocessing.get_context("spawn")
    fila = contexto.Queue()
    processos = [
        contexto.Process(target=aplicar_schema_em_processo, args=(caminho, fila)) for _ in range(8)
    ]
    for p in processos:
        p.start()
    for p in processos:
        p.join(timeout=30)
    resultados = [fila.get(timeout=5) for _ in processos]
    assert resultados == [("ok", SCHEMA_VERSION)] * len(processos)


def test_versao_mais_nova_que_a_suportada_falha(tmp_path):
    with closing(conectar(tmp_path / "x.db")) as conn:
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
        with pytest.raises(RuntimeError, match="mais nova"):
            aplicar_schema(conn)
        assert not conn.in_transaction


def test_banco_com_tabelas_e_versao_zero_falha_com_mensagem_clara(tmp_path):
    with closing(conectar(tmp_path / "x.db")) as conn:
        conn.execute("CREATE TABLE user_account (id TEXT)")
        with pytest.raises(RuntimeError, match="user_version = 0"):
            aplicar_schema(conn)
        assert not conn.in_transaction


def test_pragma_desconhecido_no_schema_falha(tmp_path, monkeypatch):
    monkeypatch.setattr(
        conexao, "ler_schema", lambda: "PRAGMA auto_vacuum = INCREMENTAL;\nCREATE TABLE a (x);"
    )
    with closing(conectar(tmp_path / "x.db")) as conn:
        with pytest.raises(RuntimeError, match="PRAGMA não suportado"):
            conexao.aplicar_schema(conn)
        assert _nomes(conn, "table") == set()


def test_comando_incompleto_no_schema_falha(tmp_path, monkeypatch):
    monkeypatch.setattr(conexao, "ler_schema", lambda: "CREATE TABLE a (x);\nCREATE TABLE b (")
    with closing(conectar(tmp_path / "x.db")) as conn:
        with pytest.raises(RuntimeError, match="incompleto"):
            conexao.aplicar_schema(conn)
        assert _nomes(conn, "table") == set()


def test_falha_no_meio_nao_deixa_schema_parcial(tmp_path, monkeypatch):
    monkeypatch.setattr(
        conexao,
        "ler_schema",
        lambda: "-- comentário; com ponto e vírgula\nCREATE TABLE a (x);\nCREATE TABLE a (x);",
    )
    with closing(conectar(tmp_path / "x.db")) as conn:
        with pytest.raises(Exception, match="already exists"):
            conexao.aplicar_schema(conn)
        assert not conn.in_transaction
        assert _nomes(conn, "table") == set()
        assert _versao(conn) == 0


class _ConexaoFalsa:
    """Simula a troca de journal_mode falhando antes de conseguir o lock."""

    def __init__(self, erros):
        self.erros = list(erros)
        self.chamadas = 0

    def execute(self, _sql):
        self.chamadas += 1
        if self.erros:
            raise self.erros.pop(0)
        return self

    def fetchone(self):
        return ("wal",)


def test_ativar_wal_repete_enquanto_o_banco_esta_travado(monkeypatch):
    monkeypatch.setattr(conexao.time, "sleep", lambda _s: None)
    travado = sqlite3.OperationalError("database is locked")
    conn = _ConexaoFalsa([travado, travado])
    assert conexao._ativar_wal(conn) == "wal"
    assert conn.chamadas == 3


def test_ativar_wal_nao_repete_outro_erro():
    conn = _ConexaoFalsa([sqlite3.OperationalError("disk I/O error")])
    with pytest.raises(sqlite3.OperationalError, match="disk I/O"):
        conexao._ativar_wal(conn)
    assert conn.chamadas == 1


def test_ativar_wal_desiste_no_prazo_do_busy_timeout(monkeypatch):
    relogio = iter(range(0, 100))
    monkeypatch.setattr(conexao.time, "monotonic", lambda: next(relogio))
    monkeypatch.setattr(conexao.time, "sleep", lambda _s: None)
    conn = _ConexaoFalsa([sqlite3.OperationalError("database is locked")] * 50)
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        conexao._ativar_wal(conn)
    assert conn.chamadas < 50
