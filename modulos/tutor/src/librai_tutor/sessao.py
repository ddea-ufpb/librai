"""Regras do ciclo de vida da sessão de prática.

REQ-13 a REQ-15, REQ-23, REQ-24, REQ-29 e REQ-58.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from librai_tutor.config import ConfigTutor
from librai_tutor.erros import (
    SemSinaisDisponiveis,
    SessaoAtivaExistente,
    SinalDesatualizado,
)
from librai_tutor.repositorio import (
    EstadoSessao,
    Pulado,
    RepositorioSessao,
    Sessao,
    SinalMudou,
    SinalResumo,
    StatusSessao,
)

TENTATIVAS_PULO = 3


@dataclass(frozen=True)
class SessaoIniciada:
    estado: EstadoSessao
    criada: bool  # False: já existia sessão ativa (REQ-15 → 200)


def escolher_sinais(publicados: list[SinalResumo], dominados: set[str], tamanho: int) -> list[str]:
    """REQ-13 revisto (F2-02): não dominados primeiro, completa com os dominados do início.

    A sessão sai em ordem de `curriculum_order`. Quem dominou todos recomeça do primeiro.
    """
    ordenados = sorted(publicados, key=lambda s: (s.curriculum_order, s.gloss, s.id))
    nao_dominados = [s for s in ordenados if s.id not in dominados]
    ja_dominados = [s for s in ordenados if s.id in dominados]
    escolhidos = (nao_dominados + ja_dominados)[:tamanho]
    return [s.id for s in sorted(escolhidos, key=lambda s: (s.curriculum_order, s.gloss, s.id))]


def iniciar_sessao(
    repo: RepositorioSessao,
    student_id: str,
    agora: datetime,
    config: ConfigTutor | None = None,
) -> SessaoIniciada:
    config = config or ConfigTutor()
    ativa = repo.sessao_ativa(student_id)
    if ativa is not None:
        return SessaoIniciada(repo.estado(ativa.id), criada=False)

    publicados = repo.sinais_publicados()
    if not publicados:
        raise SemSinaisDisponiveis("nenhum sinal publicado")
    sign_ids = escolher_sinais(publicados, repo.sinais_dominados(student_id), config.session_size)
    try:
        sessao = repo.criar_sessao(student_id, sign_ids, config, agora)
    except SessaoAtivaExistente:
        # Corrida: outra requisição criou a sessão entre a leitura e a escrita (REQ-15).
        ativa = repo.sessao_ativa(student_id)
        if ativa is None:  # pragma: no cover - a ativa só some se for encerrada no meio
            raise
        return SessaoIniciada(repo.estado(ativa.id), criada=False)
    return SessaoIniciada(repo.estado(sessao.id), criada=True)


def estado_sessao(repo: RepositorioSessao, session_id: str) -> EstadoSessao:
    return repo.estado(session_id)


def pular_sinal(
    repo: RepositorioSessao, session_id: str, expected_sign_id: str, agora: datetime
) -> EstadoSessao:
    """REQ-23. O cliente manda só o sinal esperado; a versão é lida aqui."""
    for _ in range(TENTATIVAS_PULO):
        estado = repo.estado(session_id)
        resultado = repo.pular_sinal(session_id, expected_sign_id, estado.sessao.version, agora)
        if isinstance(resultado, Pulado):
            return resultado.estado
        if isinstance(resultado, SinalMudou):
            raise SinalDesatualizado("o sinal atual mudou", resultado.estado)
        # VersaoMudou: uma tentativa do mesmo sinal foi gravada no meio; relê e tenta de novo.
    raise SinalDesatualizado("a sessão mudou durante o pulo; recarregue", repo.estado(session_id))


def posicao_depois_de_avancar(
    sessao: Sessao, agora: datetime
) -> tuple[int, StatusSessao, datetime | None]:
    """(posição, status, finished_at) depois de ADVANCE ou pulo; finished no último (REQ-22)."""
    posicao = sessao.current_position + 1
    if posicao >= len(sessao.sign_ids):
        return posicao, "finished", agora
    return posicao, "active", None


def abandonar_sessao(repo: RepositorioSessao, session_id: str, agora: datetime) -> EstadoSessao:
    return repo.abandonar(session_id, agora)
