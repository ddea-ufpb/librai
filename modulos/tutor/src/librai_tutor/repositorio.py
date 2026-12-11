"""Contrato do repositório da sessão de prática (F2-03): o tutor declara, a API implementa.

Implementações: `librai_tutor.duplos.RepositorioSessaoEmMemoria` (testes e contrato) e
`RepositorioSessaoSqlite`, que mora na API. O mesmo teste de contrato
roda contra as duas. Datas são `datetime` com fuso UTC.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from librai_tutor.config import ConfigTutor
from librai_tutor.contratos import Decision, Feedback, RecognitionResult

StatusSessao = Literal["active", "finished", "abandoned"]


@dataclass(frozen=True)
class SinalResumo:
    id: str
    gloss: str
    recognizer_label: str
    curriculum_order: int


@dataclass(frozen=True)
class Sessao:
    id: str
    student_id: str
    status: StatusSessao
    sign_ids: tuple[str, ...]
    current_position: int
    max_attempts_per_sign: int
    confidence_threshold: float
    version: int
    started_at: datetime
    finished_at: datetime | None


@dataclass(frozen=True)
class Tentativa:
    id: str
    session_id: str
    sign_id: str
    client_attempt_id: str
    attempt_number: int
    recognized_label: str | None
    confidence: float
    decision: str
    decision_reason: str
    feedback_text: str
    feedback_source: str
    model_version: str
    inference_ms: int
    total_ms: int
    created_at: datetime


@dataclass(frozen=True)
class EstadoSessao:
    """O que `get_active_session` precisa para retomar (REQ-29)."""

    sessao: Sessao
    sinal_atual: SinalResumo | None  # None quando a sessão não está active
    proxima_tentativa: int
    ultima_tentativa: Tentativa | None  # do sinal atual


@dataclass(frozen=True)
class NovaTentativa:
    """O que o grafo entrega para gravar."""

    session_id: str
    expected_sign_id: str
    expected_version: int
    client_attempt_id: str
    attempt_number: int
    reconhecimento: RecognitionResult
    decisao: Decision
    feedback: Feedback
    total_ms: int
    agora: datetime


@dataclass(frozen=True)
class Gravada:
    tentativa: Tentativa
    estado: EstadoSessao


@dataclass(frozen=True)
class Duplicada:
    """REQ-25: `client_attempt_id` já gravado; nada mudou."""

    tentativa: Tentativa


@dataclass(frozen=True)
class SinalMudou:
    """REQ-26: o sinal esperado não é o atual; nada gravado."""

    estado: EstadoSessao


@dataclass(frozen=True)
class VersaoMudou:
    """ADR-0003: outra gravação do mesmo sinal chegou antes; nada gravado."""

    estado: EstadoSessao


@dataclass(frozen=True)
class Pulado:
    estado: EstadoSessao


ResultadoGravacao = Gravada | Duplicada | SinalMudou | VersaoMudou
ResultadoPulo = Pulado | SinalMudou | VersaoMudou


class RepositorioSessao(Protocol):
    def sessao_ativa(self, student_id: str) -> Sessao | None: ...

    def sinais_publicados(self) -> list[SinalResumo]:
        """Sinais `published` em ordem de `curriculum_order` (REQ-13, REQ-45)."""
        ...

    def sinais_dominados(self, student_id: str) -> set[str]:
        """Ids com `sign_outcome = mastered` do aluno em qualquer sessão."""
        ...

    def criar_sessao(
        self, student_id: str, sign_ids: Sequence[str], config: ConfigTutor, agora: datetime
    ) -> Sessao:
        """Levanta `SessaoAtivaExistente` se o aluno já tiver sessão ativa (REQ-15)."""
        ...

    def estado(self, session_id: str) -> EstadoSessao:
        """Levanta `SessaoNaoEncontrada`."""
        ...

    def tentativa_por_client_id(self, session_id: str, client_attempt_id: str) -> Tentativa | None:
        """Leitura para a checagem de idempotência antes de reconhecer (REQ-25)."""
        ...

    def gravar_tentativa(self, nova: NovaTentativa) -> ResultadoGravacao:
        """Transação única (REQ-30). Ordem: duplicata → status → sinal → versão → grava.

        Levanta `SessaoNaoEncontrada`, `SessaoInativa` e `ValueError` se `attempt_number`
        não for o próximo da versão esperada (erro de programação do chamador).
        """
        ...

    def pular_sinal(
        self, session_id: str, expected_sign_id: str, expected_version: int, agora: datetime
    ) -> ResultadoPulo: ...

    def abandonar(self, session_id: str, agora: datetime) -> EstadoSessao: ...
