"""Tipos trocados pelo tutor (ferramentas-agente.md §2–§4).

`RecognitionResult` mora aqui (D-02): a `captura` importa este tipo para devolvê-lo, e o tutor
recebe o reconhecedor por injeção. Assim a dependência vai só de captura para tutor.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal, Protocol

DecisionKind = Literal["REPEAT", "ADVANCE"]
DecisionReason = Literal["correct", "wrong_sign", "low_confidence", "max_attempts_reached"]
Outcome = Literal["mastered", "not_mastered"]
FeedbackSource = Literal["llm", "template"]

# Pontos da mão como chegam do cliente (AttemptRequest.landmarks). O tutor não inspeciona:
# só repassa ao reconhecedor e descarta (REQ-11).
Landmarks = Mapping[str, Any]

_DECISOES = ("REPEAT", "ADVANCE")
_MOTIVOS = ("correct", "wrong_sign", "low_confidence", "max_attempts_reached")
_RESULTADO_DO_MOTIVO_ADVANCE = {"correct": "mastered", "max_attempts_reached": "not_mastered"}
_FONTES = ("llm", "template")


def validar_fracao(nome: str, valor: float) -> None:
    """Recusa valor fora de [0, 1], NaN ou não numérico, nomeando o campo."""
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        raise ValueError(f"{nome} deve ser um número em [0, 1]; recebido {valor!r}")
    if math.isnan(valor) or not 0.0 <= valor <= 1.0:
        raise ValueError(f"{nome} deve estar em [0, 1]; recebido {valor!r}")


@dataclass(frozen=True)
class RecognitionResult:
    """Resultado do reconhecedor. `label` é None quando nenhum rótulo foi reconhecido."""

    label: str | None
    confidence: float
    model_version: str
    inference_ms: int

    def __post_init__(self) -> None:
        validar_fracao("confidence", self.confidence)
        if isinstance(self.inference_ms, bool) or not isinstance(self.inference_ms, int):
            raise ValueError(f"inference_ms deve ser inteiro; recebido {self.inference_ms!r}")
        if self.inference_ms < 0:
            raise ValueError(f"inference_ms deve ser >= 0; recebido {self.inference_ms!r}")


@dataclass(frozen=True)
class Decision:
    """Decisão do tutor: REPEAT ou ADVANCE (ADR-0001). `outcome` só existe em ADVANCE."""

    decision: DecisionKind
    decision_reason: DecisionReason
    outcome: Outcome | None

    def __post_init__(self) -> None:
        if self.decision not in _DECISOES:
            raise ValueError(f"decision inválida: {self.decision!r}")
        if self.decision_reason not in _MOTIVOS:
            raise ValueError(f"decision_reason inválido: {self.decision_reason!r}")
        if self.decision == "ADVANCE":
            esperado = _RESULTADO_DO_MOTIVO_ADVANCE.get(self.decision_reason)
            if esperado is None:
                raise ValueError(
                    f"decision_reason {self.decision_reason!r} não combina com ADVANCE"
                )
            if self.outcome != esperado:
                raise ValueError(
                    f"outcome deve ser {esperado!r} para {self.decision_reason!r}; "
                    f"recebido {self.outcome!r}"
                )
        else:
            if self.decision_reason in _RESULTADO_DO_MOTIVO_ADVANCE:
                raise ValueError(f"decision_reason {self.decision_reason!r} não combina com REPEAT")
            if self.outcome is not None:
                raise ValueError(f"outcome deve ser None em REPEAT; recebido {self.outcome!r}")


@dataclass(frozen=True)
class Feedback:
    """Retorno ao aluno: até 280 caracteres, pt-BR."""

    text: str
    source: FeedbackSource

    def __post_init__(self) -> None:
        if self.source not in _FONTES:
            raise ValueError(f"source inválido: {self.source!r}")
        if not self.text.strip():
            raise ValueError("text não pode ser vazio")
        if len(self.text) > 280:
            raise ValueError(f"text passa de 280 caracteres ({len(self.text)})")


class Reconhecedor(Protocol):
    """Ferramenta `recognize_sign` (ferramentas-agente.md §2). A captura implementa (Fase 3).

    Levanta `SemMaoDetectada` (422) ou `ReconhecedorIndisponivel` (503).
    """

    async def reconhecer(self, landmarks: Landmarks) -> RecognitionResult: ...
