import asyncio
import json
import logging
import threading
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from langchain_core.callbacks import BaseCallbackHandler

from librai_tutor import RecognitionResult, iniciar_sessao
from librai_tutor import grafo as grafo_mod
from librai_tutor.duplos import (
    FakeRecognizer,
    RecognizerQueFalha,
    RepositorioSessaoEmMemoria,
    RoteiroRecognizer,
)
from librai_tutor.erros import (
    ReconhecedorIndisponivel,
    SemMaoDetectada,
    SessaoInativa,
    SessaoNaoEncontrada,
    SinalDesatualizado,
)
from librai_tutor.grafo import (
    GRAFO,
    NOS,
    EntradaTentativa,
    construir_grafo,
    processar_tentativa,
)
from librai_tutor.repositorio import NovaTentativa

AGORA = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
LANDMARKS = {"frames": [[[0.123456789, 0.987654321]] * 21] * 30, "marca": "LANDMARK-SECRETO"}


class Relogio:
    """Relógio monotônico falso: avança 10 ms a cada leitura."""

    def __init__(self):
        self.t = 100.0

    def __call__(self):
        self.t += 0.010
        return self.t


def preparar(letras="ABC"):
    repo = RepositorioSessaoEmMemoria()
    ids = {c: repo.adicionar_sinal(c, i + 1, id=f"id-{c}") for i, c in enumerate(letras)}
    estado = iniciar_sessao(repo, "aluno", AGORA).estado
    return repo, ids, estado


def entrada(estado, client_id="c1", sinal=None):
    return EntradaTentativa(estado.sessao.id, sinal or estado.sinal_atual.id, client_id, LANDMARKS)


def processar(repo, reconhecedor, ent, **kw):
    kw.setdefault("relogio", Relogio())
    kw.setdefault("agora", lambda: AGORA)
    return asyncio.run(processar_tentativa(repo, reconhecedor, ent, **kw))


# --- AC-1: estrutura ---


def test_nos_e_arestas():
    g = construir_grafo().get_graph()
    assert set(g.nodes) == {"__start__", "__end__", *NOS}
    arestas = {(e.source, e.target) for e in g.edges}
    assert {
        ("__start__", "validar"),
        ("validar", "reconhecer"),
        ("validar", "__end__"),
        ("reconhecer", "decidir"),
        ("decidir", "redigir"),
        ("redigir", "gravar"),
        ("gravar", "decidir"),
        ("gravar", "__end__"),
    } == arestas


def test_sem_checkpointer():
    assert GRAFO.checkpointer is None
    assert construir_grafo().checkpointer is None


def test_invocacoes_nao_compartilham_estado():
    repo, _, estado = preparar()
    processar(repo, FakeRecognizer("B", 0.9), entrada(estado, "c1"))
    novo = repo.estado(estado.sessao.id)
    resultado = processar(repo, FakeRecognizer("A", 0.9), entrada(novo, "c2"))
    assert resultado.tentativa.attempt_number == 2
    assert resultado.tentativa.recognized_label == "A"


# --- AC-2: ponta a ponta ---


def test_tentativa_correta_avanca():
    repo, ids, estado = preparar()
    fake = FakeRecognizer("A", 0.93, inference_ms=7)
    resultado = processar(repo, fake, entrada(estado))
    t = resultado.tentativa
    assert fake.chamadas == 1 and not resultado.reaproveitada
    assert (t.decision, t.decision_reason, t.attempt_number) == ("ADVANCE", "correct", 1)
    assert (t.feedback_text, t.feedback_source) == ("Isso! Você fez A.", "template")
    assert (t.model_version, t.inference_ms) == ("fake-1", 7)
    assert t.total_ms >= t.inference_ms and t.total_ms > 0
    assert t.created_at == AGORA
    assert resultado.estado.sinal_atual.id == ids["B"]


def test_letra_diferente_repete_com_gloss_reconhecido():
    repo, _, estado = preparar()
    resultado = processar(repo, FakeRecognizer("C", 0.99), entrada(estado))
    assert resultado.tentativa.decision_reason == "wrong_sign"
    assert resultado.tentativa.feedback_text.startswith("O sistema reconheceu C ")
    assert resultado.estado.proxima_tentativa == 2


def test_rotulo_fora_do_catalogo_usa_o_proprio_rotulo():
    repo, _, estado = preparar()
    resultado = processar(repo, FakeRecognizer("Q", 0.99), entrada(estado))
    assert "reconheceu Q " in resultado.tentativa.feedback_text


def test_nenhum_rotulo():
    repo, _, estado = preparar()
    resultado = processar(repo, FakeRecognizer(None, 0.0), entrada(estado))
    assert resultado.tentativa.feedback_text.startswith("O sistema não reconheceu a letra")


def test_limite_e_fim_da_sessao():
    repo, _, estado = preparar("A")
    roteiro = RoteiroRecognizer([RecognitionResult("B", 0.9, "m", 1)] * 3)
    for i in range(3):
        resultado = processar(repo, roteiro, entrada(repo.estado(estado.sessao.id), f"c{i}"))
    assert resultado.tentativa.decision_reason == "max_attempts_reached"
    assert resultado.estado.sessao.status == "finished"


def test_decide_next_recebe_parametros_da_sessao():
    repo = RepositorioSessaoEmMemoria()
    repo.adicionar_sinal("A", 1)
    from librai_tutor import ConfigTutor

    estado = iniciar_sessao(repo, "aluno", AGORA, ConfigTutor(5, 1, 0.95)).estado
    resultado = processar(repo, FakeRecognizer("A", 0.9), entrada(estado))
    # limiar 0,95 e máximo 1: 0,9 não basta e já é a última tentativa
    assert resultado.tentativa.decision_reason == "max_attempts_reached"


class EspiaoCallbacks(BaseCallbackHandler):
    """Registra tudo o que o LangChain entrega a callbacks/tracing."""

    def __init__(self):
        self.vistos = []

    def on_chain_start(self, serialized, inputs, **kwargs):
        self.vistos.append(repr((serialized, inputs, kwargs)))

    def on_chain_end(self, outputs, **kwargs):
        self.vistos.append(repr((outputs, kwargs)))


def test_landmarks_nunca_passam_por_callbacks_nem_estado(monkeypatch):
    espiao = EspiaoCallbacks()
    original = grafo_mod.GRAFO

    class ComEspiao:
        async def ainvoke(self, inicial, config):
            assert "landmarks" not in inicial
            return await original.ainvoke(inicial, config={**config, "callbacks": [espiao]})

    monkeypatch.setattr(grafo_mod, "GRAFO", ComEspiao())
    repo, _, estado = preparar()
    resultado = processar(repo, FakeRecognizer("A", 0.9), entrada(estado))
    assert resultado.tentativa.decision_reason == "correct"
    assert espiao.vistos, "o espião precisa ter visto os nós"
    assert not any("LANDMARK-SECRETO" in v or "0.123456789" in v for v in espiao.vistos)


def test_bolsa_entrega_uma_vez():
    bolsa = grafo_mod._Bolsa(LANDMARKS)
    assert "LANDMARK" not in repr(bolsa)
    assert bolsa.retirar() is LANDMARKS and bolsa.vazia
    with pytest.raises(RuntimeError):
        bolsa.retirar()


def test_log_uma_linha_json_sem_landmarks(caplog):
    repo, _, estado = preparar()
    with caplog.at_level(logging.INFO, logger="librai_tutor.grafo"):
        resultado = processar(repo, FakeRecognizer("A", 0.9, inference_ms=3), entrada(estado))
    linhas = [r for r in caplog.records if r.name == "librai_tutor.grafo"]
    assert len(linhas) == 1
    registro = json.loads(linhas[0].getMessage())
    assert registro == {
        "event": "attempt",
        "session_id": estado.sessao.id,
        "attempt_id": resultado.tentativa.id,
        "decision": "ADVANCE",
        "decision_reason": "correct",
        "feedback_source": "template",
        "inference_ms": 3,
        "total_ms": resultado.tentativa.total_ms,
        "reaproveitada": False,
    }
    assert "LANDMARK" not in caplog.text and "0.1234" not in caplog.text


def test_repr_da_entrada_omite_landmarks():
    assert "LANDMARK" not in repr(EntradaTentativa("s", "x", "c", LANDMARKS))


def test_redator_injetado_e_usado():
    class Redator:
        async def redigir(self, contexto):
            return f"Boa, {contexto.gloss}!"

    repo, _, estado = preparar()
    resultado = processar(repo, FakeRecognizer("A", 0.9), entrada(estado), redator=Redator())
    assert (resultado.tentativa.feedback_text, resultado.tentativa.feedback_source) == (
        "Boa, A!",
        "llm",
    )


# --- AC-3: idempotência e erros antes de gravar ---


def test_client_id_repetido_nao_chama_reconhecedor():
    repo, _, estado = preparar()
    primeira = processar(repo, FakeRecognizer("B", 0.9), entrada(estado, "c1"))
    fake = FakeRecognizer("A", 0.9)
    segunda = processar(repo, fake, entrada(estado, "c1"))
    assert fake.chamadas == 0
    assert segunda.reaproveitada and segunda.tentativa == primeira.tentativa
    assert segunda.estado.sessao.version == primeira.estado.sessao.version


def test_sessao_inativa_nao_chama_reconhecedor():
    repo, _, estado = preparar()
    repo.abandonar(estado.sessao.id, AGORA)
    fake = FakeRecognizer("A", 0.9)
    with pytest.raises(SessaoInativa):
        processar(repo, fake, entrada(estado))
    assert fake.chamadas == 0


def test_sinal_desatualizado_nao_chama_reconhecedor():
    repo, ids, estado = preparar()
    fake = FakeRecognizer("A", 0.9)
    with pytest.raises(SinalDesatualizado) as erro:
        processar(repo, fake, entrada(estado, sinal=ids["B"]))
    assert fake.chamadas == 0
    assert erro.value.codigo == "stale_sign"
    assert erro.value.estado.sinal_atual.id == ids["A"]


def test_sessao_inexistente():
    repo, _, estado = preparar()
    with pytest.raises(SessaoNaoEncontrada):
        processar(repo, FakeRecognizer("A", 0.9), replace(entrada(estado), session_id="x"))


@pytest.mark.parametrize(
    "erro", [SemMaoDetectada("poucos quadros"), ReconhecedorIndisponivel("fila cheia", 2)]
)
def test_erro_do_reconhecedor_propaga_sem_gravar(erro):
    repo, _, estado = preparar()
    with pytest.raises(type(erro)) as capturado:
        processar(repo, RecognizerQueFalha(erro), entrada(estado))
    assert capturado.value is erro
    depois = repo.estado(estado.sessao.id)
    assert depois.sessao.version == 0 and depois.proxima_tentativa == 1


# --- AC-4: conflito de versão (§5) ---


class RepoComConcorrente(RepositorioSessaoEmMemoria):
    """Antes de cada uma das primeiras `vezes` gravações, outra tentativa do mesmo sinal grava."""

    def __init__(self, vezes, label="B", confianca=0.3):
        super().__init__()
        self.vezes = vezes
        self.intrusas = 0
        self.label = label
        self.confianca = confianca

    def gravar_tentativa(self, nova: NovaTentativa):
        if self.intrusas < self.vezes:
            self.intrusas += 1
            estado = self.estado(nova.session_id)
            from librai_tutor import decide_next

            r = RecognitionResult(self.label, self.confianca, "outro", 1)
            decisao = decide_next(
                estado.sinal_atual.recognizer_label,
                r,
                estado.proxima_tentativa,
                estado.sessao.max_attempts_per_sign,
                estado.sessao.confidence_threshold,
            )
            intrusa = replace(
                nova,
                client_attempt_id=f"intrusa-{self.intrusas}",
                expected_version=estado.sessao.version,
                attempt_number=estado.proxima_tentativa,
                reconhecimento=r,
                decisao=decisao,
            )
            super().gravar_tentativa(intrusa)
        return super().gravar_tentativa(nova)


def preparar_concorrente(vezes, letras="ABC"):
    repo = RepoComConcorrente(vezes)
    for i, c in enumerate(letras):
        repo.adicionar_sinal(c, i + 1, id=f"id-{c}")
    return repo, iniciar_sessao(repo, "aluno", AGORA).estado


def test_conflito_refaz_decisao_sem_reconhecer_de_novo():
    repo, estado = preparar_concorrente(1)
    fake = FakeRecognizer("A", 0.5)
    resultado = processar(repo, fake, entrada(estado))
    assert fake.chamadas == 1
    assert resultado.tentativa.attempt_number == 2
    assert resultado.tentativa.decision_reason == "low_confidence"


def test_conflito_que_atinge_o_limite_vira_max_attempts():
    repo, estado = preparar_concorrente(2)
    resultado = processar(repo, FakeRecognizer("A", 0.5), entrada(estado))
    assert resultado.tentativa.attempt_number == 3
    assert resultado.tentativa.decision_reason == "max_attempts_reached"
    assert resultado.estado.sessao.current_position == 1


def _sem_limite(repo, estado):
    # máximo maior para que as intrusas não encerrem o sinal
    sessao = repo._sessoes[estado.sessao.id]
    repo._sessoes[estado.sessao.id] = replace(sessao, max_attempts_per_sign=10)
    return repo.estado(estado.sessao.id)


def test_tres_conflitos_ainda_gravam_na_quarta():
    repo, estado = preparar_concorrente(3, "A")
    estado = _sem_limite(repo, estado)
    fake = FakeRecognizer("A", 0.5)
    resultado = processar(repo, fake, entrada(estado))
    assert fake.chamadas == 1
    assert resultado.tentativa.attempt_number == 4


def test_quatro_conflitos_viram_503():
    repo, estado = preparar_concorrente(4, "A")
    estado = _sem_limite(repo, estado)
    with pytest.raises(ReconhecedorIndisponivel) as erro:
        processar(repo, FakeRecognizer("A", 0.5), entrada(estado))
    assert erro.value.retry_after == 1 and erro.value.codigo == "recognizer_unavailable"


def test_concorrente_que_avanca_o_sinal_vira_stale():
    repo = RepoComConcorrente(1, label="A", confianca=0.99)
    repo.adicionar_sinal("A", 1, id="id-A")
    repo.adicionar_sinal("B", 2, id="id-B")
    estado = iniciar_sessao(repo, "aluno", AGORA).estado
    with pytest.raises(SinalDesatualizado) as erro:
        processar(repo, FakeRecognizer("A", 0.5), entrada(estado))
    assert erro.value.estado.sinal_atual.id == "id-B"


class RepoDuplicaNaGravacao(RepositorioSessaoEmMemoria):
    """O mesmo client id é gravado por outra requisição entre validar e gravar."""

    def gravar_tentativa(self, nova):
        if self.tentativa_por_client_id(nova.session_id, nova.client_attempt_id) is None:
            super().gravar_tentativa(nova)
        return super().gravar_tentativa(nova)


def test_duplicada_na_gravacao_devolve_a_existente():
    repo = RepoDuplicaNaGravacao()
    repo.adicionar_sinal("A", 1)
    repo.adicionar_sinal("B", 2)
    estado = iniciar_sessao(repo, "aluno", AGORA).estado
    resultado = processar(repo, FakeRecognizer("A", 0.9), entrada(estado))
    assert resultado.reaproveitada
    assert resultado.estado.sessao.current_position == 1


class RepoQueConfereThread(RepositorioSessaoEmMemoria):
    """Como a conexão sqlite3: só pode ser usado na thread que o criou."""

    def __init__(self):
        super().__init__()
        self.dona = threading.get_ident()
        self.chamadas = 0

    def __getattribute__(self, nome):
        if not nome.startswith("_") and nome not in ("dona", "chamadas"):
            if threading.get_ident() != object.__getattribute__(self, "dona"):
                raise AssertionError(f"{nome} chamado fora da thread dona")
            object.__setattr__(self, "chamadas", object.__getattribute__(self, "chamadas") + 1)
        return object.__getattribute__(self, nome)


def test_repositorio_usado_so_na_thread_do_loop():
    repo = RepoQueConfereThread()
    repo.adicionar_sinal("A", 1)
    repo.adicionar_sinal("B", 2)
    estado = iniciar_sessao(repo, "aluno", AGORA).estado
    antes = repo.chamadas
    resultado = processar(repo, FakeRecognizer("A", 0.9), entrada(estado))
    assert resultado.tentativa.decision_reason == "correct"
    assert repo.chamadas > antes


def test_roteiro_levanta_excecao_do_roteiro_e_acusa_fim():
    roteiro = RoteiroRecognizer([SemMaoDetectada("sem mão"), RecognitionResult("A", 0.9, "m", 0)])
    with pytest.raises(SemMaoDetectada):
        asyncio.run(roteiro.reconhecer({}))
    assert asyncio.run(roteiro.reconhecer({})).label == "A"
    with pytest.raises(AssertionError, match="esgotado"):
        asyncio.run(roteiro.reconhecer({}))
    assert roteiro.chamadas == 2


class RepoGravaDepoisDoEstado(RepositorioSessaoEmMemoria):
    """Outra requisição com o mesmo client id grava logo depois de uma leitura do estado."""

    def __init__(self):
        super().__init__()
        self.pendente = None

    def estado(self, session_id):
        lido = super().estado(session_id)
        if self.pendente is not None:
            nova, self.pendente = self.pendente, None
            super().gravar_tentativa(nova)
        return lido


def test_duplicata_concorrente_devolve_estado_coerente():
    repo = RepoGravaDepoisDoEstado()
    repo.adicionar_sinal("A", 1, id="id-A")
    repo.adicionar_sinal("B", 2, id="id-B")
    estado = iniciar_sessao(repo, "aluno", AGORA).estado
    r = RecognitionResult("B", 0.9, "outro", 1)
    from librai_tutor import decide_next
    from librai_tutor.contratos import Feedback

    repo.pendente = NovaTentativa(
        session_id=estado.sessao.id,
        expected_sign_id="id-A",
        expected_version=0,
        client_attempt_id="c1",
        attempt_number=1,
        reconhecimento=r,
        decisao=decide_next("A", r, 1, 3, 0.8),
        feedback=Feedback("texto", "template"),
        total_ms=1,
        agora=AGORA,
    )
    resultado = processar(repo, FakeRecognizer("A", 0.9), entrada(estado, "c1"))
    assert resultado.reaproveitada
    assert resultado.tentativa.recognized_label == "B"
    assert resultado.estado.sessao.version == 1  # estado de depois da gravação concorrente
