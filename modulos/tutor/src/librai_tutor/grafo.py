"""Grafo do tutor: validar → reconhecer → decidir → redigir → gravar (C-03, ADR-0006).

`StateGraph` compilado uma vez, sem checkpointer, invocado por tentativa com estado novo. As
dependências (repositório, reconhecedor, redator, relógios) chegam por
`config["configurable"]`, nunca pelo estado. Os landmarks também não entram no estado: o
estado é entregue aos callbacks e ao tracing do LangChain. Eles ficam numa `_Bolsa` em
`configurable`, que `reconhecer` esvazia ao ler; nunca chegam ao repositório nem ao log (REQ-11).

Conflito de versão com o mesmo sinal (ferramentas-agente.md §5): volta a `decidir` com o
número de tentativa atualizado, reaproveitando o `RecognitionResult`, e tenta gravar de novo
até 3 vezes (4 gravações no total); depois,
`ReconhecedorIndisponivel(retry_after=1)`.

Todos os nós são `async`: o LangGraph roda nós síncronos numa thread do executor, e a conexão
`sqlite3` do repositório só pode ser usada na thread que a criou. As chamadas ao repositório
são curtas (SQLite local) e rodam no próprio loop.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from librai_tutor.contratos import Decision, Feedback, Landmarks, RecognitionResult, Reconhecedor
from librai_tutor.decisao import decide_next
from librai_tutor.erros import ReconhecedorIndisponivel, SessaoInativa, SinalDesatualizado
from librai_tutor.feedback import Redator, generate_feedback
from librai_tutor.repositorio import (
    Duplicada,
    EstadoSessao,
    Gravada,
    NovaTentativa,
    RepositorioSessao,
    SinalMudou,
    Tentativa,
)

MAX_REGRAVACOES = 3
NOS = ("validar", "reconhecer", "decidir", "redigir", "gravar")

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class EntradaTentativa:
    session_id: str
    expected_sign_id: str
    client_attempt_id: str
    landmarks: Landmarks

    def __repr__(self) -> str:  # nunca expõe landmarks em log ou traceback (REQ-11)
        return (
            f"EntradaTentativa(session_id={self.session_id!r}, "
            f"expected_sign_id={self.expected_sign_id!r}, "
            f"client_attempt_id={self.client_attempt_id!r}, landmarks=<omitidos>)"
        )


@dataclass(frozen=True)
class ResultadoTentativa:
    tentativa: Tentativa
    estado: EstadoSessao
    reaproveitada: bool  # True: client_attempt_id já gravado (REQ-25 → 200)


class _Bolsa:
    """Guarda os landmarks fora do estado do grafo; `retirar` entrega uma vez e esquece."""

    def __init__(self, landmarks: Landmarks) -> None:
        self._landmarks: Landmarks | None = landmarks

    def retirar(self) -> Landmarks:
        landmarks, self._landmarks = self._landmarks, None
        if landmarks is None:
            raise RuntimeError("landmarks já foram entregues ao reconhecedor")
        return landmarks

    @property
    def vazia(self) -> bool:
        return self._landmarks is None

    def __repr__(self) -> str:
        return "_Bolsa(<landmarks omitidos>)"


class EstadoGrafo(TypedDict, total=False):
    """Campos de `TutorState` (ferramentas-agente.md §1) usados por tentativa."""

    session_id: str
    expected_sign_id: str
    client_attempt_id: str
    inicio: float
    gloss: str
    expected_label: str
    attempt_number: int
    expected_version: int
    max_attempts_per_sign: int
    confidence_threshold: float
    reconhecimento: RecognitionResult
    decisao: Decision
    recognized_gloss: str | None
    feedback: Feedback
    conflitos: int
    tentativa: Tentativa
    estado_final: EstadoSessao
    reaproveitada: bool


def _deps(config: RunnableConfig) -> dict[str, Any]:
    return config["configurable"]


def _alvo(estado: EstadoSessao) -> dict[str, Any]:
    """Campos do sinal atual e da sessão que `decidir` e `gravar` usam."""
    sessao, sinal = estado.sessao, estado.sinal_atual
    return {
        "gloss": sinal.gloss,
        "expected_label": sinal.recognizer_label,
        "attempt_number": estado.proxima_tentativa,
        "expected_version": sessao.version,
        "max_attempts_per_sign": sessao.max_attempts_per_sign,
        "confidence_threshold": sessao.confidence_threshold,
    }


async def validar(state: EstadoGrafo, config: RunnableConfig) -> dict[str, Any]:
    repo: RepositorioSessao = _deps(config)["repo"]
    # Duplicata antes do estado: se a outra requisição gravar entre as duas leituras, o
    # estado lido depois já inclui a tentativa encontrada.
    existente = repo.tentativa_por_client_id(state["session_id"], state["client_attempt_id"])
    estado = repo.estado(state["session_id"])
    if existente is not None:
        return {"tentativa": existente, "estado_final": estado, "reaproveitada": True}
    if estado.sessao.status != "active":
        raise SessaoInativa(f"sessão {estado.sessao.status}")
    if estado.sinal_atual is None or estado.sinal_atual.id != state["expected_sign_id"]:
        raise SinalDesatualizado("o sinal atual mudou", estado)
    return {**_alvo(estado), "conflitos": 0}


async def reconhecer(state: EstadoGrafo, config: RunnableConfig) -> dict[str, Any]:
    deps = _deps(config)
    reconhecedor: Reconhecedor = deps["reconhecedor"]
    resultado = await reconhecedor.reconhecer(deps["bolsa"].retirar())  # descarta já (REQ-11)
    return {"reconhecimento": resultado}


async def decidir(state: EstadoGrafo) -> dict[str, Any]:
    decisao = decide_next(
        state["expected_label"],
        state["reconhecimento"],
        state["attempt_number"],
        state["max_attempts_per_sign"],
        state["confidence_threshold"],
    )
    return {"decisao": decisao}


async def redigir(state: EstadoGrafo, config: RunnableConfig) -> dict[str, Any]:
    deps = _deps(config)
    repo: RepositorioSessao = deps["repo"]
    label = state["reconhecimento"].label
    recognized_gloss = None
    if label is not None:
        por_rotulo = {s.recognizer_label: s.gloss for s in repo.sinais_publicados()}
        recognized_gloss = por_rotulo.get(label, label)  # para letras, gloss = label
    feedback = await generate_feedback(
        state["gloss"],
        state["decisao"],
        recognized_gloss,
        state["attempt_number"],
        state["max_attempts_per_sign"],
        redator=deps.get("redator"),
    )
    return {"recognized_gloss": recognized_gloss, "feedback": feedback}


async def gravar(state: EstadoGrafo, config: RunnableConfig) -> dict[str, Any]:
    deps = _deps(config)
    repo: RepositorioSessao = deps["repo"]
    total_ms = int((deps["relogio"]() - state["inicio"]) * 1000)
    nova = NovaTentativa(
        session_id=state["session_id"],
        expected_sign_id=state["expected_sign_id"],
        expected_version=state["expected_version"],
        client_attempt_id=state["client_attempt_id"],
        attempt_number=state["attempt_number"],
        reconhecimento=state["reconhecimento"],
        decisao=state["decisao"],
        feedback=state["feedback"],
        total_ms=total_ms,
        agora=deps["agora"](),
    )
    resultado = repo.gravar_tentativa(nova)
    if isinstance(resultado, Gravada):
        return {"tentativa": resultado.tentativa, "estado_final": resultado.estado}
    if isinstance(resultado, Duplicada):
        estado = repo.estado(state["session_id"])
        return {"tentativa": resultado.tentativa, "estado_final": estado, "reaproveitada": True}
    if isinstance(resultado, SinalMudou):
        raise SinalDesatualizado("o sinal atual mudou", resultado.estado)
    # VersaoMudou: outra tentativa do mesmo sinal gravou antes (§5).
    conflitos = state["conflitos"] + 1
    if conflitos > MAX_REGRAVACOES:
        raise ReconhecedorIndisponivel("conflito de versão persistente", retry_after=1)
    return {**_alvo(resultado.estado), "conflitos": conflitos}


def _depois_de_validar(state: EstadoGrafo) -> str:
    return END if "tentativa" in state else "reconhecer"


def _depois_de_gravar(state: EstadoGrafo) -> str:
    return END if "tentativa" in state else "decidir"


def construir_grafo():
    grafo = StateGraph(EstadoGrafo)
    grafo.add_node("validar", validar)
    grafo.add_node("reconhecer", reconhecer)
    grafo.add_node("decidir", decidir)
    grafo.add_node("redigir", redigir)
    grafo.add_node("gravar", gravar)
    grafo.add_edge(START, "validar")
    grafo.add_conditional_edges("validar", _depois_de_validar, ["reconhecer", END])
    grafo.add_edge("reconhecer", "decidir")
    grafo.add_edge("decidir", "redigir")
    grafo.add_edge("redigir", "gravar")
    grafo.add_conditional_edges("gravar", _depois_de_gravar, ["decidir", END])
    return grafo.compile()


GRAFO = construir_grafo()


async def processar_tentativa(
    repo: RepositorioSessao,
    reconhecedor: Reconhecedor,
    entrada: EntradaTentativa,
    *,
    redator: Redator | None = None,
    relogio: Callable[[], float] = time.monotonic,
    agora: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> ResultadoTentativa:
    """Processa uma tentativa. Erros do tutor e do reconhecedor propagam sem gravar nada."""
    inicial: EstadoGrafo = {
        "session_id": entrada.session_id,
        "expected_sign_id": entrada.expected_sign_id,
        "client_attempt_id": entrada.client_attempt_id,
        "inicio": relogio(),
    }
    config: RunnableConfig = {
        "configurable": {
            "repo": repo,
            "bolsa": _Bolsa(entrada.landmarks),
            "reconhecedor": reconhecedor,
            "redator": redator,
            "relogio": relogio,
            "agora": agora,
        }
    }
    final = await GRAFO.ainvoke(inicial, config=config)
    resultado = ResultadoTentativa(
        final["tentativa"], final["estado_final"], final.get("reaproveitada", False)
    )
    _registrar(resultado)
    return resultado


def _registrar(resultado: ResultadoTentativa) -> None:
    """Uma linha JSON por tentativa (REQ-49), sem landmarks nem texto do aluno."""
    t = resultado.tentativa
    _log.info(
        json.dumps(
            {
                "event": "attempt",
                "session_id": t.session_id,
                "attempt_id": t.id,
                "decision": t.decision,
                "decision_reason": t.decision_reason,
                "feedback_source": t.feedback_source,
                "inference_ms": t.inference_ms,
                "total_ms": t.total_ms,
                "reaproveitada": resultado.reaproveitada,
            }
        )
    )
