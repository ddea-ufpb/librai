"""`generate_feedback`: retorno ao aluno por template, com redator opcional.

Contrato em ferramentas-agente.md §4.

Só `LIBRAI_LLM_PROVIDER=none` funciona nesta fase (C-07). Um redator injetado que passe do
tempo-limite, levante exceção ou devolva texto vazio cai no template (REQ-21). O redator nunca
altera a decisão (REQ-20): recebe só os seis campos de `ContextoFeedback`.
"""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Protocol

from librai_tutor.contratos import Decision, DecisionKind, DecisionReason, Feedback

LLM_TIMEOUT = 3.0
FEEDBACK_MAX = 280

TEMPLATES: dict[str, str] = {
    "correct": "Isso! Você fez {gloss}.",
    "wrong_sign": (
        "O sistema reconheceu {recognized_gloss} nesta tentativa. "
        "Quer rever o exemplo e tentar de novo?"
    ),
    "low_confidence": "Quase lá — tente de novo com a mão bem no centro do quadro.",
    "max_attempts_reached": "Vamos seguir e voltar a {gloss} depois.",
}
# Lacuna da spec: wrong_sign sem rótulo reconhecido (RecognitionResult.label = None).
TEMPLATE_SEM_ROTULO = (
    "O sistema não reconheceu a letra nesta tentativa. Quer rever o exemplo e tentar de novo?"
)

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ContextoFeedback:
    """Tudo o que um redator pode ver: nada de aluno, sessão ou landmarks."""

    gloss: str
    decision: DecisionKind
    decision_reason: DecisionReason
    recognized_gloss: str | None
    attempt_number: int
    max_attempts_per_sign: int


class Redator(Protocol):
    async def redigir(self, contexto: ContextoFeedback) -> str: ...


def texto_template(gloss: str, decision: Decision, recognized_gloss: str | None) -> str:
    if decision.decision_reason == "wrong_sign" and not recognized_gloss:
        texto = TEMPLATE_SEM_ROTULO
    else:
        texto = TEMPLATES[decision.decision_reason].format(
            gloss=gloss, recognized_gloss=recognized_gloss
        )
    return texto[:FEEDBACK_MAX]


async def generate_feedback(
    gloss: str,
    decision: Decision,
    recognized_gloss: str | None,
    attempt_number: int,
    max_attempts_per_sign: int,
    *,
    redator: Redator | None = None,
    tempo_limite: float = LLM_TIMEOUT,
) -> Feedback:
    template = Feedback(texto_template(gloss, decision, recognized_gloss), "template")
    if redator is None:
        return template

    contexto = ContextoFeedback(
        gloss=gloss,
        decision=decision.decision,
        decision_reason=decision.decision_reason,
        recognized_gloss=recognized_gloss,
        attempt_number=attempt_number,
        max_attempts_per_sign=max_attempts_per_sign,
    )
    try:
        texto = await asyncio.wait_for(redator.redigir(contexto), timeout=tempo_limite)
    except TimeoutError:
        _log.warning("feedback: redator passou de %.1f s; usando template", tempo_limite)
        return template
    except Exception as erro:  # qualquer falha do redator cai no template (REQ-21)
        _log.warning("feedback: redator falhou (%s); usando template", type(erro).__name__)
        return template

    if not isinstance(texto, str) or not texto.strip():
        _log.warning("feedback: redator devolveu texto vazio; usando template")
        return template
    return Feedback(texto.strip()[:FEEDBACK_MAX], "llm")


def redator_do_ambiente() -> Redator | None:
    """Escolhe o redator por `LIBRAI_LLM_PROVIDER` (padrão `none`)."""
    provedor = os.environ.get("LIBRAI_LLM_PROVIDER", "none").strip() or "none"
    if provedor == "none":
        return None
    if provedor in ("local", "api"):
        raise NotImplementedError(
            f"LIBRAI_LLM_PROVIDER={provedor!r}: o redator por LLM chega em plano próprio (C-07)"
        )
    raise ValueError(f"LIBRAI_LLM_PROVIDER inválido: {provedor!r} (use none, local ou api)")
