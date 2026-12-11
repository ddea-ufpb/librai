"""Duplos de teste do tutor (D-02). Fiéis ao contrato: o mesmo teste roda contra o SQLite."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime

from librai_tutor.config import ConfigTutor
from librai_tutor.contratos import Landmarks, RecognitionResult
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


@dataclass(frozen=True)
class _Resultado:
    outcome: str
    attempts_count: int
    best_confidence: float | None
    decided_at: datetime


class RepositorioSessaoEmMemoria:
    """Repositório em memória com as mesmas regras do SQLite.

    Simula as restrições do schema: uma sessão ativa por aluno, `client_attempt_id` único por
    sessão, número de tentativa único por (sessão, sinal) e um resultado por (sessão, sinal).
    """

    def __init__(self, novo_id: Callable[[], str] = lambda: str(uuid.uuid4())) -> None:
        self._novo_id = novo_id
        self._sinais: dict[str, tuple[SinalResumo, str]] = {}
        self._sessoes: dict[str, Sessao] = {}
        self._tentativas: list[Tentativa] = []
        self._resultados: dict[tuple[str, str], _Resultado] = {}

    # --- auxiliares para popular (testes e demo) ---

    def adicionar_sinal(
        self,
        gloss: str,
        curriculum_order: int,
        *,
        recognizer_label: str | None = None,
        status: str = "published",
        id: str | None = None,
    ) -> str:
        sinal_id = id or self._novo_id()
        resumo = SinalResumo(sinal_id, gloss, recognizer_label or gloss, curriculum_order)
        self._sinais[sinal_id] = (resumo, status)
        return sinal_id

    def mudar_status_sinal(self, sinal_id: str, status: str) -> None:
        resumo, _ = self._sinais[sinal_id]
        self._sinais[sinal_id] = (resumo, status)

    # --- contrato ---

    def sessao_ativa(self, student_id: str) -> Sessao | None:
        for sessao in self._sessoes.values():
            if sessao.student_id == student_id and sessao.status == "active":
                return sessao
        return None

    def sinais_publicados(self) -> list[SinalResumo]:
        publicados = [r for r, status in self._sinais.values() if status == "published"]
        return sorted(publicados, key=lambda s: (s.curriculum_order, s.gloss, s.id))

    def sinais_dominados(self, student_id: str) -> set[str]:
        return {
            sign_id
            for (session_id, sign_id), r in self._resultados.items()
            if r.outcome == "mastered" and self._sessoes[session_id].student_id == student_id
        }

    def criar_sessao(
        self, student_id: str, sign_ids: Sequence[str], config: ConfigTutor, agora: datetime
    ) -> Sessao:
        if self.sessao_ativa(student_id) is not None:
            raise SessaoAtivaExistente(student_id)
        sessao = Sessao(
            id=self._novo_id(),
            student_id=student_id,
            status="active",
            sign_ids=tuple(sign_ids),
            current_position=0,
            max_attempts_per_sign=config.max_attempts_per_sign,
            confidence_threshold=config.confidence_threshold,
            version=0,
            started_at=agora,
            finished_at=None,
        )
        self._sessoes[sessao.id] = sessao
        return sessao

    def estado(self, session_id: str) -> EstadoSessao:
        sessao = self._sessao(session_id)
        if sessao.status != "active" or sessao.current_position >= len(sessao.sign_ids):
            return EstadoSessao(sessao, None, 1, None)
        sign_id = sessao.sign_ids[sessao.current_position]
        do_sinal = self._tentativas_do_sinal(session_id, sign_id)
        ultima = max(do_sinal, key=lambda t: t.attempt_number, default=None)
        return EstadoSessao(sessao, self._sinais[sign_id][0], len(do_sinal) + 1, ultima)

    def tentativa_por_client_id(self, session_id: str, client_attempt_id: str) -> Tentativa | None:
        return self._por_client_id(session_id, client_attempt_id)

    def gravar_tentativa(self, nova: NovaTentativa) -> ResultadoGravacao:
        sessao = self._sessao(nova.session_id)
        existente = self._por_client_id(nova.session_id, nova.client_attempt_id)
        if existente is not None:
            return Duplicada(existente)
        if sessao.status != "active":
            raise SessaoInativa(f"sessão {sessao.status}")
        estado = self.estado(sessao.id)
        if estado.sinal_atual is None or estado.sinal_atual.id != nova.expected_sign_id:
            return SinalMudou(estado)
        if sessao.version != nova.expected_version:
            return VersaoMudou(estado)
        if nova.attempt_number != estado.proxima_tentativa:
            raise ValueError(
                f"attempt_number {nova.attempt_number} não é o próximo "
                f"({estado.proxima_tentativa}) da versão {sessao.version}"
            )

        tentativa = Tentativa(
            id=self._novo_id(),
            session_id=sessao.id,
            sign_id=nova.expected_sign_id,
            client_attempt_id=nova.client_attempt_id,
            attempt_number=nova.attempt_number,
            recognized_label=nova.reconhecimento.label,
            confidence=nova.reconhecimento.confidence,
            decision=nova.decisao.decision,
            decision_reason=nova.decisao.decision_reason,
            feedback_text=nova.feedback.text,
            feedback_source=nova.feedback.source,
            model_version=nova.reconhecimento.model_version,
            inference_ms=nova.reconhecimento.inference_ms,
            total_ms=nova.total_ms,
            created_at=nova.agora,
        )
        self._tentativas.append(tentativa)
        if nova.decisao.decision == "ADVANCE":
            do_sinal = self._tentativas_do_sinal(sessao.id, nova.expected_sign_id)
            self._resultados[(sessao.id, nova.expected_sign_id)] = _Resultado(
                outcome=nova.decisao.outcome or "",
                attempts_count=nova.attempt_number,
                best_confidence=max(t.confidence for t in do_sinal),
                decided_at=nova.agora,
            )
            self._avancar(sessao, nova.agora)
        else:
            self._sessoes[sessao.id] = replace(sessao, version=sessao.version + 1)
        return Gravada(tentativa, self.estado(sessao.id))

    def pular_sinal(
        self, session_id: str, expected_sign_id: str, expected_version: int, agora: datetime
    ) -> ResultadoPulo:
        sessao = self._sessao(session_id)
        if sessao.status != "active":
            raise SessaoInativa(f"sessão {sessao.status}")
        estado = self.estado(session_id)
        if estado.sinal_atual is None or estado.sinal_atual.id != expected_sign_id:
            return SinalMudou(estado)
        if sessao.version != expected_version:
            return VersaoMudou(estado)
        do_sinal = self._tentativas_do_sinal(session_id, expected_sign_id)
        self._resultados[(session_id, expected_sign_id)] = _Resultado(
            outcome="skipped",
            attempts_count=len(do_sinal),
            best_confidence=max((t.confidence for t in do_sinal), default=None),
            decided_at=agora,
        )
        self._avancar(sessao, agora)
        return Pulado(self.estado(session_id))

    def abandonar(self, session_id: str, agora: datetime) -> EstadoSessao:
        sessao = self._sessao(session_id)
        if sessao.status != "active":
            raise SessaoInativa(f"sessão {sessao.status}")
        self._sessoes[session_id] = replace(
            sessao, status="abandoned", finished_at=agora, version=sessao.version + 1
        )
        return self.estado(session_id)

    # --- internos ---

    def _sessao(self, session_id: str) -> Sessao:
        try:
            return self._sessoes[session_id]
        except KeyError:
            raise SessaoNaoEncontrada(session_id) from None

    def _por_client_id(self, session_id: str, client_attempt_id: str) -> Tentativa | None:
        for t in self._tentativas:
            if t.session_id == session_id and t.client_attempt_id == client_attempt_id:
                return t
        return None

    def _tentativas_do_sinal(self, session_id: str, sign_id: str) -> list[Tentativa]:
        return [t for t in self._tentativas if t.session_id == session_id and t.sign_id == sign_id]

    def _avancar(self, sessao: Sessao, agora: datetime) -> None:
        posicao, status, finished_at = posicao_depois_de_avancar(sessao, agora)
        self._sessoes[sessao.id] = replace(
            sessao,
            current_position=posicao,
            status=status,
            finished_at=finished_at,
            version=sessao.version + 1,
        )


class FakeRecognizer:
    """Reconhecedor que sempre devolve o mesmo resultado e conta as chamadas."""

    def __init__(
        self,
        label: str | None,
        confidence: float,
        model_version: str = "fake-1",
        inference_ms: int = 0,
    ) -> None:
        self.resultado = RecognitionResult(label, confidence, model_version, inference_ms)
        self.chamadas = 0

    async def reconhecer(self, landmarks: Landmarks) -> RecognitionResult:
        self.chamadas += 1
        return self.resultado


class RoteiroRecognizer:
    """Devolve os resultados em sequência; um item que é exceção é levantado."""

    def __init__(self, roteiro: Sequence[RecognitionResult | Exception]) -> None:
        self._roteiro = list(roteiro)
        self.chamadas = 0

    async def reconhecer(self, landmarks: Landmarks) -> RecognitionResult:
        if self.chamadas >= len(self._roteiro):
            raise AssertionError(f"roteiro esgotado depois de {self.chamadas} chamadas")
        item = self._roteiro[self.chamadas]
        self.chamadas += 1
        if isinstance(item, Exception):
            raise item
        return item


class RecognizerQueFalha:
    def __init__(self, erro: Exception) -> None:
        self.erro = erro
        self.chamadas = 0

    async def reconhecer(self, landmarks: Landmarks) -> RecognitionResult:
        self.chamadas += 1
        raise self.erro
