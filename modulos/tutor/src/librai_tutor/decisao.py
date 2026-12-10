"""`decide_next`: regra de decisão determinística (ferramentas-agente.md §3, ADR-0001)."""

from __future__ import annotations

from librai_tutor.contratos import Decision, RecognitionResult, validar_fracao


def _validar_inteiro_positivo(nome: str, valor: int) -> None:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise ValueError(f"{nome} deve ser inteiro >= 1; recebido {valor!r}")


def decide_next(
    expected_label: str,
    recognition: RecognitionResult,
    attempt_number: int,
    max_attempts_per_sign: int,
    confidence_threshold: float,
) -> Decision:
    """Decide REPEAT ou ADVANCE. Função pura: sem relógio, aleatoriedade nem I/O.

    | rótulo igual | confiança >= limiar | tentativa >= máx | decisão                       |
    |--------------|---------------------|------------------|-------------------------------|
    | sim          | sim                 | qualquer         | ADVANCE correct mastered      |
    | não / None   | qualquer            | não              | REPEAT wrong_sign             |
    | sim          | não                 | não              | REPEAT low_confidence         |
    | demais       |                     | sim              | ADVANCE max_attempts_reached  |

    Confiança exatamente igual ao limiar conta como suficiente.
    """
    if not isinstance(expected_label, str) or not expected_label:
        raise ValueError(f"expected_label deve ser texto não vazio; recebido {expected_label!r}")
    if not isinstance(recognition, RecognitionResult):
        raise ValueError(f"recognition deve ser RecognitionResult; recebido {recognition!r}")
    _validar_inteiro_positivo("attempt_number", attempt_number)
    _validar_inteiro_positivo("max_attempts_per_sign", max_attempts_per_sign)
    validar_fracao("confidence_threshold", confidence_threshold)

    rotulo_igual = recognition.label == expected_label
    if rotulo_igual and recognition.confidence >= confidence_threshold:
        return Decision("ADVANCE", "correct", "mastered")
    if attempt_number >= max_attempts_per_sign:
        return Decision("ADVANCE", "max_attempts_reached", "not_mastered")
    if rotulo_igual:
        return Decision("REPEAT", "low_confidence", None)
    return Decision("REPEAT", "wrong_sign", None)
