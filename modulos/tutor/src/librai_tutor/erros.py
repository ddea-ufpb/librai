"""Erros do tutor. `codigo` é o `error.code` do OpenAPI (schema `Error`)."""

from __future__ import annotations


class ErroTutor(Exception):
    codigo: str = "internal"


class SemSinaisDisponiveis(ErroTutor):
    """REQ-14: nenhum sinal publicado."""

    codigo = "no_signs_available"


class SessaoInativa(ErroTutor):
    """REQ-24: a sessão não está `active`."""

    codigo = "session_not_active"


class SessaoNaoEncontrada(ErroTutor):
    codigo = "not_found"


class SinalDesatualizado(ErroTutor):
    """REQ-26: o sinal esperado pelo cliente não é o sinal atual da sessão."""

    codigo = "stale_sign"

    def __init__(self, mensagem: str, estado: object | None = None) -> None:
        super().__init__(mensagem)
        self.estado = estado  # EstadoSessao atual, devolvido junto do 409 (REQ-26)


class SemMaoDetectada(ErroTutor):
    """REQ-28: poucos quadros com mão; não conta como tentativa (422)."""

    codigo = "no_hand_detected"


class ReconhecedorIndisponivel(ErroTutor):
    """REQ-27 e §5: reconhecedor lento/fila cheia ou conflito persistente (503 + Retry-After)."""

    codigo = "recognizer_unavailable"

    def __init__(self, mensagem: str, retry_after: int = 1) -> None:
        super().__init__(mensagem)
        self.retry_after = retry_after


class SessaoAtivaExistente(ErroTutor):
    """Interno: o índice único de sessão ativa barrou a criação (REQ-15). Nunca chega ao HTTP."""

    codigo = "session_active"
