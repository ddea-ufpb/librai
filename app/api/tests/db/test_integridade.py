"""AC-5: scripts/check_integrity.sql acusa exatamente as sessões inconsistentes (QS-01)."""

from pathlib import Path

from fabricas_db import resultado, sessao, sinal, usuario

CONSULTA = (Path(__file__).resolve().parents[4] / "scripts/check_integrity.sql").read_text(
    encoding="utf-8"
)


def _inconsistentes(conn):
    return [tuple(linha) for linha in conn.execute(CONSULTA)]


def _sinais(conn, quantidade):
    admin = usuario(conn, role="admin")
    return [sinal(conn, admin["id"], curriculum_order=i + 1)["id"] for i in range(quantidade)]


def test_banco_consistente_nao_devolve_nada(conn):
    a, b = _sinais(conn, 2)
    sessao(conn, usuario(conn)["id"])
    andamento = sessao(conn, usuario(conn)["id"], current_position=2)
    resultado(conn, andamento["id"], a)
    resultado(conn, andamento["id"], b, outcome="skipped")
    assert _inconsistentes(conn) == []


def test_sessao_que_avancou_sem_resultado_e_acusada(conn):
    a, b, c = _sinais(conn, 3)
    ok = sessao(conn, usuario(conn)["id"], current_position=1)
    resultado(conn, ok["id"], a)
    quebrada = sessao(conn, usuario(conn)["id"], current_position=3)
    resultado(conn, quebrada["id"], b)
    assert _inconsistentes(conn) == [(quebrada["id"], 3, 1)]
