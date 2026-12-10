"""Configuração do tutor (requisitos.md, constantes): tamanho da sessão, tentativas e limiar."""

from __future__ import annotations

from dataclasses import dataclass

from librai_tutor.contratos import validar_fracao


@dataclass(frozen=True)
class ConfigTutor:
    session_size: int = 5
    max_attempts_per_sign: int = 3
    confidence_threshold: float = 0.80

    def __post_init__(self) -> None:
        for nome in ("session_size", "max_attempts_per_sign"):
            valor = getattr(self, nome)
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
                raise ValueError(f"{nome} deve ser inteiro >= 1; recebido {valor!r}")
        validar_fracao("confidence_threshold", self.confidence_threshold)
