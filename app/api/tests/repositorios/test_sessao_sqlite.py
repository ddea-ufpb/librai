"""Só SQLite: concorrência real entre conexões, atomicidade sob falha e integridade (QS-01)."""

import sqlite3
import threading
from contextlib import closing
from pathlib import Path

import pytest
from apoio_sessao import agora, nova_tentativa

from librai_api.db import conectar
from librai_api.repositorios import RepositorioSessaoSqlite
from librai_api.repositorios.sessao_sqlite import SinalAusente
from librai_tutor import iniciar_sessao
from librai_tutor.erros import SessaoInativa
from librai_tutor.repositorio import Duplicada, Gravada, SinalMudou, VersaoMudou

CONSULTA_INTEGRIDADE = (
    Path(__file__).resolve().parents[4] / "scripts/check_integrity.sql"
).read_text(encoding="utf-8")

THREADS = 8


def preparar(amb, letras="ABCDE"):
    for i, c in enumerate(letras):
        amb.sinal(c, i + 1)
    aluno = amb.aluno()
    return aluno, iniciar_sessao(amb.repo, aluno, agora()).estado


def em_paralelo(caminho, funcao, quantas):
    barreira = threading.Barrier(quantas)
    resultados, erros = [None] * quantas, []

    def alvo(i):
        try:
            with closing(conectar(caminho)) as conn:
                repo = RepositorioSessaoSqlite(conn)
                barreira.wait()
                resultados[i] = funcao(repo, i)
        except Exception as erro:  # noqa: BLE001 - o teste precisa ver qualquer falha
            erros.append(erro)

    threads = [threading.Thread(target=alvo, args=(i,)) for i in range(quantas)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert not erros, erros
    return resultados


def test_oito_threads_mesma_versao_exatamente_uma_grava(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    novas = [nova_tentativa(estado, "B", 0.9, f"t{i}") for i in range(THREADS)]
    resultados = em_paralelo(
        sqlite_amb.caminho, lambda repo, i: repo.gravar_tentativa(novas[i]), THREADS
    )
    assert sum(isinstance(r, Gravada) for r in resultados) == 1
    assert all(isinstance(r, Gravada | VersaoMudou) for r in resultados)
    numeros = sqlite_amb.conn.execute(
        "SELECT attempt_number, COUNT(*) FROM attempt GROUP BY attempt_number"
    ).fetchall()
    assert [tuple(n) for n in numeros] == [(1, 1)]
    versao = sqlite_amb.conn.execute("SELECT version FROM practice_session").fetchone()[0]
    assert versao == 1


def test_oito_threads_mesmo_client_id_uma_grava_demais_duplicada(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    nova = nova_tentativa(estado, "A", 0.9, "mesmo")
    resultados = em_paralelo(
        sqlite_amb.caminho, lambda repo, i: repo.gravar_tentativa(nova), THREADS
    )
    assert sum(isinstance(r, Gravada) for r in resultados) == 1
    assert sum(isinstance(r, Duplicada) for r in resultados) == THREADS - 1
    assert sqlite_amb.conn.execute("SELECT COUNT(*) FROM attempt").fetchone()[0] == 1


def test_duas_threads_iniciando_sessao_criam_uma_so(sqlite_amb):
    for i, c in enumerate("ABC"):
        sqlite_amb.sinal(c, i + 1)
    aluno = sqlite_amb.aluno()
    resultados = em_paralelo(
        sqlite_amb.caminho, lambda repo, i: iniciar_sessao(repo, aluno, agora()), 2
    )
    assert len({r.estado.sessao.id for r in resultados}) == 1
    assert sorted(r.criada for r in resultados) == [False, True]
    ativas = sqlite_amb.conn.execute(
        "SELECT COUNT(*) FROM practice_session WHERE status = 'active'"
    ).fetchone()[0]
    assert ativas == 1


def test_falha_entre_insert_e_update_nao_grava_nada(sqlite_amb, monkeypatch):
    _, estado = preparar(sqlite_amb)

    def explode(*args, **kwargs):
        raise RuntimeError("queda no meio da transação")

    monkeypatch.setattr(RepositorioSessaoSqlite, "_atualizar_sessao", explode)
    with pytest.raises(RuntimeError, match="queda"):
        sqlite_amb.repo.gravar_tentativa(nova_tentativa(estado, "A", 0.9, "x1"))
    assert sqlite_amb.conn.execute("SELECT COUNT(*) FROM attempt").fetchone()[0] == 0
    assert sqlite_amb.conn.execute("SELECT COUNT(*) FROM sign_outcome").fetchone()[0] == 0
    linha = sqlite_amb.conn.execute(
        "SELECT version, current_position FROM practice_session"
    ).fetchone()
    assert tuple(linha) == (0, 0)
    assert not sqlite_amb.conn.in_transaction


def test_unique_que_escapa_da_checagem_vira_versao_mudou(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    # Uma linha com número 2 sem passar pelo repositório: a contagem diz "próxima = 2", e o
    # UNIQUE (session_id, sign_id, attempt_number) barra o INSERT, como numa corrida.
    sqlite_amb.conn.execute(
        "INSERT INTO attempt (id, session_id, sign_id, client_attempt_id, attempt_number, "
        "recognized_label, confidence, decision, decision_reason, feedback_text, "
        "feedback_source, model_version, inference_ms, total_ms, created_at) "
        "VALUES ('intrusa', ?, ?, 'outro', 2, 'A', 0.5, 'REPEAT', 'low_confidence', 'x', "
        "'template', 'm', 1, 1, '2026-12-10T12:00:00+00:00')",
        (estado.sessao.id, estado.sinal_atual.id),
    )
    nova = nova_tentativa(estado, "A", 0.5, "x1", attempt_number=2)
    resultado = sqlite_amb.repo.gravar_tentativa(nova)
    assert isinstance(resultado, VersaoMudou)


def test_unique_com_mesmo_client_id_vira_duplicada(sqlite_amb, monkeypatch):
    _, estado = preparar(sqlite_amb)
    gravada = sqlite_amb.repo.gravar_tentativa(nova_tentativa(estado, "A", 0.5, "x1"))
    # Checagem de duplicata cega na primeira leitura, como numa corrida entre leitura e INSERT.
    original = RepositorioSessaoSqlite._por_client_id
    chamadas = []

    def cego_na_primeira(self, session_id, client_attempt_id):
        chamadas.append(1)
        return None if len(chamadas) == 1 else original(self, session_id, client_attempt_id)

    monkeypatch.setattr(RepositorioSessaoSqlite, "_por_client_id", cego_na_primeira)
    repetida = nova_tentativa(gravada.estado, "A", 0.5, "x1")
    assert sqlite_amb.repo.gravar_tentativa(repetida) == Duplicada(gravada.tentativa)


def test_reclassificacao_com_sinal_mudado_vira_sinal_mudou(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    sqlite_amb.repo.gravar_tentativa(nova_tentativa(estado, "A", 0.9, "x1"))  # avança para B
    velha = nova_tentativa(estado, "A", 0.9, "x2")
    resultado = sqlite_amb.repo._reclassificar(velha)
    assert isinstance(resultado, SinalMudou)
    assert resultado.estado.sinal_atual.id == estado.sessao.sign_ids[1]


def test_integridade_depois_de_sessao_completa(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    roteiro = [("A", 0.9), ("C", 0.9), ("B", 0.9), ("X", 0.1), ("X", 0.1), ("X", 0.1)]
    for i, (label, conf) in enumerate(roteiro):
        estado = sqlite_amb.repo.gravar_tentativa(
            nova_tentativa(estado, label, conf, f"r{i}")
        ).estado
    from librai_tutor import pular_sinal

    estado = pular_sinal(sqlite_amb.repo, estado.sessao.id, estado.sinal_atual.id, agora())
    estado = sqlite_amb.repo.gravar_tentativa(nova_tentativa(estado, "E", 0.99, "fim")).estado
    assert estado.sessao.status == "finished"
    assert list(sqlite_amb.conn.execute(CONSULTA_INTEGRIDADE)) == []
    saidas = sqlite_amb.conn.execute(
        "SELECT outcome FROM sign_outcome ORDER BY decided_at"
    ).fetchall()
    assert [s[0] for s in saidas] == [
        "mastered",
        "mastered",
        "not_mastered",
        "skipped",
        "mastered",
    ]


def test_data_sem_fuso_e_recusada(sqlite_amb):
    from datetime import datetime

    from librai_tutor import ConfigTutor

    with pytest.raises(ValueError, match="fuso"):
        sqlite_amb.repo.criar_sessao(sqlite_amb.aluno(), [], ConfigTutor(), datetime(2026, 1, 1))


def test_aluno_inexistente_nao_vira_sessao_ativa_existente(sqlite_amb):
    from librai_tutor import ConfigTutor

    with pytest.raises(sqlite3.IntegrityError):
        sqlite_amb.repo.criar_sessao("fantasma", [], ConfigTutor(), agora())


# --- Achados do /code-review ---


def test_integrity_error_que_nao_e_unique_de_attempt_sobe(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    # sign_outcome já existe para (sessão, sinal): a PK barra o INSERT do ADVANCE.
    sqlite_amb.conn.execute(
        "INSERT INTO sign_outcome (session_id, sign_id, outcome, attempts_count, decided_at) "
        "VALUES (?, ?, 'skipped', 0, '2026-12-10T12:00:00+00:00')",
        (estado.sessao.id, estado.sinal_atual.id),
    )
    with pytest.raises(sqlite3.IntegrityError, match="sign_outcome"):
        sqlite_amb.repo.gravar_tentativa(nova_tentativa(estado, "A", 0.9, "x1"))
    assert sqlite_amb.conn.execute("SELECT COUNT(*) FROM attempt").fetchone()[0] == 0
    assert not sqlite_amb.conn.in_transaction


def test_reclassificacao_de_sessao_encerrada_e_sessao_inativa(sqlite_amb):
    _, estado = preparar(sqlite_amb, "A")
    sqlite_amb.repo.gravar_tentativa(nova_tentativa(estado, "A", 0.9, "x1"))  # finaliza
    with pytest.raises(SessaoInativa):
        sqlite_amb.repo._reclassificar(nova_tentativa(estado, "A", 0.9, "x2"))


class _ConexaoCommitFalha:
    """Embrulha a conexão real e faz o COMMIT falhar uma vez."""

    def __init__(self, conn):
        self._conn = conn
        self.falhar = True

    def execute(self, sql, *args):
        if sql == "COMMIT" and self.falhar:
            self.falhar = False
            raise sqlite3.OperationalError("disk I/O error (simulado)")
        return self._conn.execute(sql, *args)

    @property
    def in_transaction(self):
        return self._conn.in_transaction


def test_commit_que_falha_nao_deixa_transacao_aberta(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    embrulho = _ConexaoCommitFalha(sqlite_amb.conn)
    repo = RepositorioSessaoSqlite(embrulho)
    with pytest.raises(sqlite3.OperationalError, match="simulado"):
        repo.gravar_tentativa(nova_tentativa(estado, "A", 0.5, "x1"))
    assert not sqlite_amb.conn.in_transaction
    assert sqlite_amb.conn.execute("SELECT COUNT(*) FROM attempt").fetchone()[0] == 0
    assert isinstance(repo.gravar_tentativa(nova_tentativa(estado, "A", 0.5, "x1")), Gravada)


def test_sinal_ausente_da_erro_explicito(sqlite_amb):
    _, estado = preparar(sqlite_amb)
    sqlite_amb.conn.execute(
        "UPDATE practice_session SET sign_ids = ? WHERE id = ?",
        ('["nao-existe"]', estado.sessao.id),
    )
    with pytest.raises(SinalAusente, match="nao-existe"):
        sqlite_amb.repo.estado(estado.sessao.id)
    assert not sqlite_amb.conn.in_transaction
