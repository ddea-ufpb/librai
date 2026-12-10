"""Monta `NovaTentativa` como o grafo (02-03) vai montar: decide_next + template."""

import itertools
from datetime import UTC, datetime, timedelta

from librai_tutor import RecognitionResult, decide_next
from librai_tutor.contratos import Feedback
from librai_tutor.feedback import texto_template
from librai_tutor.repositorio import EstadoSessao, NovaTentativa

INICIO = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
_relogio = itertools.count()


def agora() -> datetime:
    return INICIO + timedelta(seconds=next(_relogio))


def nova_tentativa(
    estado: EstadoSessao,
    label: str | None,
    confianca: float,
    client_id: str,
    *,
    attempt_number: int | None = None,
    expected_sign_id: str | None = None,
    expected_version: int | None = None,
) -> NovaTentativa:
    sessao = estado.sessao
    numero = attempt_number or estado.proxima_tentativa
    reconhecimento = RecognitionResult(label, confianca, "fake-1", 7)
    decisao = decide_next(
        estado.sinal_atual.recognizer_label,
        reconhecimento,
        numero,
        sessao.max_attempts_per_sign,
        sessao.confidence_threshold,
    )
    feedback = Feedback(texto_template(estado.sinal_atual.gloss, decisao, label), "template")
    return NovaTentativa(
        session_id=sessao.id,
        expected_sign_id=expected_sign_id or estado.sinal_atual.id,
        expected_version=sessao.version if expected_version is None else expected_version,
        client_attempt_id=client_id,
        attempt_number=numero,
        reconhecimento=reconhecimento,
        decisao=decisao,
        feedback=feedback,
        total_ms=12,
        agora=agora(),
    )
