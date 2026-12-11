"""`RepositorioSessao` do tutor sobre o SQLite único (ADR-0003, ADR-0005, REQ-30).

Toda escrita é uma transação `BEGIN IMMEDIATE`: o SQLite serializa os escritores, então a
leitura de versão e a gravação acontecem sem que outro escritor intercale. O `WHERE version = ?`
e os `UNIQUE` do schema continuam como segunda barreira.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime

from librai_tutor.config import ConfigTutor
from librai_tutor.erros import SessaoAtivaExistente, SessaoInativa, SessaoNaoEncontrada
from librai_tutor.repositorio import (
    Duplicada,
    EstadoSessao,
    Gravada,
    NovaTentativa,
    Pulado,
    ResultadoGravacao,
    ResultadoPulo,
    Sessao,
    SinalMudou,
    SinalResumo,
    Tentativa,
    VersaoMudou,
)
from librai_tutor.sessao import posicao_depois_de_avancar

_COLUNAS_TENTATIVA = (
    "id, session_id, sign_id, client_attempt_id, attempt_number, recognized_label, confidence, "
    "decision, decision_reason, feedback_text, feedback_source, model_version, inference_ms, "
    "total_ms, created_at"
)


_UNIQUE_ATTEMPT = "UNIQUE constraint failed: attempt."


class SinalAusente(LookupError):
    """Um id de `sign_ids` não existe em `sign` (sinais são arquivados, nunca apagados)."""


class ConflitoInesperado(RuntimeError):
    """O UPDATE com versão não afetou linha dentro de BEGIN IMMEDIATE: não deveria acontecer."""


def _texto(data: datetime) -> str:
    if data.tzinfo is None:
        raise ValueError("datas precisam de fuso horário (UTC)")
    return data.isoformat()


def _data(texto: str | None) -> datetime | None:
    return None if texto is None else datetime.fromisoformat(texto)


def _sessao(linha: sqlite3.Row) -> Sessao:
    return Sessao(
        id=linha["id"],
        student_id=linha["student_id"],
        status=linha["status"],
        sign_ids=tuple(json.loads(linha["sign_ids"])),
        current_position=linha["current_position"],
        max_attempts_per_sign=linha["max_attempts_per_sign"],
        confidence_threshold=linha["confidence_threshold"],
        version=linha["version"],
        started_at=_data(linha["started_at"]),
        finished_at=_data(linha["finished_at"]),
    )


def _tentativa(linha: sqlite3.Row) -> Tentativa:
    campos = dict(linha)
    campos["created_at"] = _data(campos["created_at"])
    return Tentativa(**campos)


class RepositorioSessaoSqlite:
    def __init__(
        self, conn: sqlite3.Connection, novo_id: Callable[[], str] = lambda: str(uuid.uuid4())
    ) -> None:
        self._conn = conn
        self._novo_id = novo_id

    # --- transações ---

    @contextmanager
    def _transacao(self) -> Iterator[None]:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._conn.execute("COMMIT")
        except BaseException:
            # Inclui falha do próprio COMMIT: a conexão nunca fica com transação aberta.
            if self._conn.in_transaction:
                self._conn.execute("ROLLBACK")
            raise

    @contextmanager
    def _leitura(self) -> Iterator[None]:
        """Instantâneo consistente para leituras de várias consultas (WAL)."""
        self._conn.execute("BEGIN")
        try:
            yield
        finally:
            self._conn.execute("COMMIT")

    # --- contrato ---

    def sessao_ativa(self, student_id: str) -> Sessao | None:
        linha = self._conn.execute(
            "SELECT * FROM practice_session WHERE student_id = ? AND status = 'active'",
            (student_id,),
        ).fetchone()
        return None if linha is None else _sessao(linha)

    def sinais_publicados(self) -> list[SinalResumo]:
        linhas = self._conn.execute(
            "SELECT id, gloss, recognizer_label, curriculum_order FROM sign "
            "WHERE status = 'published' ORDER BY curriculum_order, gloss, id"
        ).fetchall()
        return [SinalResumo(**dict(linha)) for linha in linhas]

    def sinais_dominados(self, student_id: str) -> set[str]:
        linhas = self._conn.execute(
            "SELECT DISTINCT so.sign_id FROM sign_outcome AS so "
            "JOIN practice_session AS ps ON ps.id = so.session_id "
            "WHERE ps.student_id = ? AND so.outcome = 'mastered'",
            (student_id,),
        ).fetchall()
        return {linha[0] for linha in linhas}

    def criar_sessao(
        self, student_id: str, sign_ids: Sequence[str], config: ConfigTutor, agora: datetime
    ) -> Sessao:
        session_id = self._novo_id()
        try:
            with self._transacao():
                self._conn.execute(
                    "INSERT INTO practice_session (id, student_id, status, sign_ids, "
                    "current_position, max_attempts_per_sign, confidence_threshold, version, "
                    "started_at) VALUES (?, ?, 'active', ?, 0, ?, ?, 0, ?)",
                    (
                        session_id,
                        student_id,
                        json.dumps(list(sign_ids)),
                        config.max_attempts_per_sign,
                        config.confidence_threshold,
                        _texto(agora),
                    ),
                )
        except sqlite3.IntegrityError as erro:
            if "practice_session.student_id" in str(erro):  # ux_session_one_active (REQ-15)
                raise SessaoAtivaExistente(student_id) from erro
            raise
        return self._ler_sessao(session_id)

    def estado(self, session_id: str) -> EstadoSessao:
        with self._leitura():
            return self._ler_estado(self._ler_sessao(session_id))

    def tentativa_por_client_id(self, session_id: str, client_attempt_id: str) -> Tentativa | None:
        return self._por_client_id(session_id, client_attempt_id)

    def gravar_tentativa(self, nova: NovaTentativa) -> ResultadoGravacao:
        try:
            with self._transacao():
                return self._gravar(nova)
        except sqlite3.IntegrityError as erro:
            # Só os UNIQUE de `attempt` indicam corrida (nada foi gravado); FK, PK de
            # sign_outcome e CHECK são violações reais e sobem.
            if not str(erro).startswith(_UNIQUE_ATTEMPT):
                raise
            return self._reclassificar(nova)

    def pular_sinal(
        self, session_id: str, expected_sign_id: str, expected_version: int, agora: datetime
    ) -> ResultadoPulo:
        with self._transacao():
            sessao = self._ler_sessao(session_id)
            if sessao.status != "active":
                raise SessaoInativa(f"sessão {sessao.status}")
            estado = self._ler_estado(sessao)
            if estado.sinal_atual is None or estado.sinal_atual.id != expected_sign_id:
                return SinalMudou(estado)
            if sessao.version != expected_version:
                return VersaoMudou(estado)
            self._conn.execute(
                "INSERT INTO sign_outcome (session_id, sign_id, outcome, attempts_count, "
                "best_confidence, decided_at) "
                "SELECT ?, ?, 'skipped', COUNT(*), MAX(confidence), ? FROM attempt "
                "WHERE session_id = ? AND sign_id = ?",
                (session_id, expected_sign_id, _texto(agora), session_id, expected_sign_id),
            )
            self._avancar(sessao, agora)
            return Pulado(self._ler_estado(self._ler_sessao(session_id)))

    def abandonar(self, session_id: str, agora: datetime) -> EstadoSessao:
        with self._transacao():
            sessao = self._ler_sessao(session_id)
            if sessao.status != "active":
                raise SessaoInativa(f"sessão {sessao.status}")
            self._atualizar_sessao(sessao, sessao.current_position, "abandoned", agora)
            return self._ler_estado(self._ler_sessao(session_id))

    # --- internos (sempre dentro de uma transação aberta pelo chamador) ---

    def _gravar(self, nova: NovaTentativa) -> ResultadoGravacao:
        sessao = self._ler_sessao(nova.session_id)
        existente = self._por_client_id(nova.session_id, nova.client_attempt_id)
        if existente is not None:
            return Duplicada(existente)
        if sessao.status != "active":
            raise SessaoInativa(f"sessão {sessao.status}")
        estado = self._ler_estado(sessao)
        if estado.sinal_atual is None or estado.sinal_atual.id != nova.expected_sign_id:
            return SinalMudou(estado)
        if sessao.version != nova.expected_version:
            return VersaoMudou(estado)
        if nova.attempt_number != estado.proxima_tentativa:
            raise ValueError(
                f"attempt_number {nova.attempt_number} não é o próximo "
                f"({estado.proxima_tentativa}) da versão {sessao.version}"
            )

        tentativa_id = self._novo_id()
        r = nova.reconhecimento
        self._conn.execute(
            f"INSERT INTO attempt ({_COLUNAS_TENTATIVA}) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                tentativa_id,
                sessao.id,
                nova.expected_sign_id,
                nova.client_attempt_id,
                nova.attempt_number,
                r.label,
                r.confidence,
                nova.decisao.decision,
                nova.decisao.decision_reason,
                nova.feedback.text,
                nova.feedback.source,
                r.model_version,
                r.inference_ms,
                nova.total_ms,
                _texto(nova.agora),
            ),
        )
        if nova.decisao.decision == "ADVANCE":
            self._conn.execute(
                "INSERT INTO sign_outcome (session_id, sign_id, outcome, attempts_count, "
                "best_confidence, decided_at) "
                "SELECT ?, ?, ?, ?, MAX(confidence), ? FROM attempt "
                "WHERE session_id = ? AND sign_id = ?",
                (
                    sessao.id,
                    nova.expected_sign_id,
                    nova.decisao.outcome,
                    nova.attempt_number,
                    _texto(nova.agora),
                    sessao.id,
                    nova.expected_sign_id,
                ),
            )
            self._avancar(sessao, nova.agora)
        else:
            self._atualizar_sessao(sessao, sessao.current_position, "active", None)

        linha = self._conn.execute(
            f"SELECT {_COLUNAS_TENTATIVA} FROM attempt WHERE id = ?", (tentativa_id,)
        ).fetchone()
        return Gravada(_tentativa(linha), self._ler_estado(self._ler_sessao(sessao.id)))

    def _reclassificar(self, nova: NovaTentativa) -> ResultadoGravacao:
        with self._leitura():
            existente = self._por_client_id(nova.session_id, nova.client_attempt_id)
            if existente is not None:
                return Duplicada(existente)
            sessao = self._ler_sessao(nova.session_id)
            if sessao.status != "active":
                raise SessaoInativa(f"sessão {sessao.status}")
            estado = self._ler_estado(sessao)
        if estado.sinal_atual is None or estado.sinal_atual.id != nova.expected_sign_id:
            return SinalMudou(estado)
        return VersaoMudou(estado)

    def _avancar(self, sessao: Sessao, agora: datetime) -> None:
        posicao, status, finished_at = posicao_depois_de_avancar(sessao, agora)
        self._atualizar_sessao(sessao, posicao, status, finished_at)

    def _atualizar_sessao(
        self, sessao: Sessao, posicao: int, status: str, finished_at: datetime | None
    ) -> None:
        cursor = self._conn.execute(
            "UPDATE practice_session SET current_position = ?, status = ?, finished_at = ?, "
            "version = version + 1 WHERE id = ? AND version = ?",
            (
                posicao,
                status,
                None if finished_at is None else _texto(finished_at),
                sessao.id,
                sessao.version,
            ),
        )
        if cursor.rowcount != 1:  # pragma: no cover - impossível sob BEGIN IMMEDIATE
            raise ConflitoInesperado(f"sessão {sessao.id} mudou dentro da transação")

    def _ler_sessao(self, session_id: str) -> Sessao:
        linha = self._conn.execute(
            "SELECT * FROM practice_session WHERE id = ?", (session_id,)
        ).fetchone()
        if linha is None:
            raise SessaoNaoEncontrada(session_id)
        return _sessao(linha)

    def _ler_estado(self, sessao: Sessao) -> EstadoSessao:
        if sessao.status != "active" or sessao.current_position >= len(sessao.sign_ids):
            return EstadoSessao(sessao, None, 1, None)
        sign_id = sessao.sign_ids[sessao.current_position]
        sinal = self._conn.execute(
            "SELECT id, gloss, recognizer_label, curriculum_order FROM sign WHERE id = ?",
            (sign_id,),
        ).fetchone()
        if sinal is None:
            raise SinalAusente(f"sinal {sign_id} da sessão {sessao.id} não existe")
        ultima = self._conn.execute(
            f"SELECT {_COLUNAS_TENTATIVA} FROM attempt WHERE session_id = ? AND sign_id = ? "
            "ORDER BY attempt_number DESC LIMIT 1",
            (sessao.id, sign_id),
        ).fetchone()
        quantas = self._conn.execute(
            "SELECT COUNT(*) FROM attempt WHERE session_id = ? AND sign_id = ?",
            (sessao.id, sign_id),
        ).fetchone()[0]
        return EstadoSessao(
            sessao,
            SinalResumo(**dict(sinal)),
            quantas + 1,
            None if ultima is None else _tentativa(ultima),
        )

    def _por_client_id(self, session_id: str, client_attempt_id: str) -> Tentativa | None:
        linha = self._conn.execute(
            f"SELECT {_COLUNAS_TENTATIVA} FROM attempt "
            "WHERE session_id = ? AND client_attempt_id = ?",
            (session_id, client_attempt_id),
        ).fetchone()
        return None if linha is None else _tentativa(linha)
