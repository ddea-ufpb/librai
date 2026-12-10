from datetime import UTC, datetime

import pytest

from librai_tutor import ConfigTutor, iniciar_sessao, pular_sinal
from librai_tutor.duplos import RepositorioSessaoEmMemoria
from librai_tutor.erros import (
    SemSinaisDisponiveis,
    SessaoAtivaExistente,
    SinalDesatualizado,
)
from librai_tutor.repositorio import SinalResumo, VersaoMudou
from librai_tutor.sessao import escolher_sinais, posicao_depois_de_avancar

AGORA = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
LETRAS = "ABCDEFGIL"


def sinais(n):
    return [SinalResumo(f"id-{c}", c, c, i + 1) for i, c in enumerate(LETRAS[:n])]


# --- REQ-13 revisto (F2-02) ---


def test_sem_dominados_pega_os_primeiros_em_ordem():
    assert escolher_sinais(sinais(9), set(), 5) == [f"id-{c}" for c in "ABCDE"]


def test_nao_dominados_primeiro():
    dominados = {f"id-{c}" for c in "ABCDE"}
    # escolhe F, G, I, L e completa com A; a sessão sai em curriculum_order
    assert escolher_sinais(sinais(9), dominados, 5) == [f"id-{c}" for c in "AFGIL"]


def test_sessao_sai_em_curriculum_order_mesmo_completando_com_dominados():
    dominados = {f"id-{c}" for c in "ABCDEFG"}
    assert escolher_sinais(sinais(9), dominados, 5) == [f"id-{c}" for c in "ABCIL"]


def test_quem_dominou_todos_recomeca_do_primeiro():
    todos = {s.id for s in sinais(9)}
    assert escolher_sinais(sinais(9), todos, 5) == [f"id-{c}" for c in "ABCDE"]


def test_menos_sinais_que_o_tamanho():
    assert escolher_sinais(sinais(3), set(), 5) == ["id-A", "id-B", "id-C"]


def test_ordem_de_entrada_nao_importa():
    assert escolher_sinais(list(reversed(sinais(9))), set(), 2) == ["id-A", "id-B"]


# --- iniciar_sessao (REQ-13, REQ-14, REQ-15) ---


def repo_com(n=6, **status):
    repo = RepositorioSessaoEmMemoria()
    ids = {c: repo.adicionar_sinal(c, i + 1, id=f"id-{c}") for i, c in enumerate(LETRAS[:n])}
    for letra, st in status.items():
        repo.mudar_status_sinal(ids[letra], st)
    return repo


def test_cria_sessao_com_config():
    repo = repo_com()
    iniciada = iniciar_sessao(repo, "aluno", AGORA)
    sessao = iniciada.estado.sessao
    assert iniciada.criada
    assert sessao.status == "active" and sessao.current_position == 0 and sessao.version == 0
    assert sessao.sign_ids == tuple(f"id-{c}" for c in "ABCDE")
    assert (sessao.max_attempts_per_sign, sessao.confidence_threshold) == (3, 0.80)
    assert iniciada.estado.sinal_atual.gloss == "A"
    assert iniciada.estado.proxima_tentativa == 1


def test_so_sinais_publicados():
    repo = repo_com(A="draft", B="in_review", C="archived")
    sessao = iniciar_sessao(repo, "aluno", AGORA).estado.sessao
    assert sessao.sign_ids == ("id-D", "id-E", "id-F")


def test_config_customizada():
    sessao = iniciar_sessao(repo_com(), "aluno", AGORA, ConfigTutor(2, 4, 0.5)).estado.sessao
    assert (len(sessao.sign_ids), sessao.max_attempts_per_sign, sessao.confidence_threshold) == (
        2,
        4,
        0.5,
    )


def test_sessao_ativa_existente_e_devolvida():
    repo = repo_com()
    primeira = iniciar_sessao(repo, "aluno", AGORA)
    segunda = iniciar_sessao(repo, "aluno", AGORA)
    assert not segunda.criada
    assert segunda.estado.sessao.id == primeira.estado.sessao.id


def test_sem_sinais_publicados():
    with pytest.raises(SemSinaisDisponiveis) as erro:
        iniciar_sessao(repo_com(2, A="draft", B="archived"), "aluno", AGORA)
    assert erro.value.codigo == "no_signs_available"


class RepoComCorrida(RepositorioSessaoEmMemoria):
    """Simula outra requisição criando a sessão entre a leitura e a escrita."""

    def criar_sessao(self, student_id, sign_ids, config, agora):
        super().criar_sessao(student_id, sign_ids, config, agora)
        raise SessaoAtivaExistente(student_id)


def test_corrida_na_criacao_devolve_a_sessao_que_venceu():
    repo = RepoComCorrida()
    repo.adicionar_sinal("A", 1)
    iniciada = iniciar_sessao(repo, "aluno", AGORA)
    assert not iniciada.criada
    assert iniciada.estado.sessao.status == "active"


def test_config_invalida():
    for kwargs in (
        {"session_size": 0},
        {"max_attempts_per_sign": True},
        {"confidence_threshold": 2},
    ):
        with pytest.raises(ValueError):
            ConfigTutor(**kwargs)


# --- pular_sinal: tradução de resultados ---


def test_pular_sinal_errado_vira_stale_sign_com_estado():
    repo = repo_com()
    estado = iniciar_sessao(repo, "aluno", AGORA).estado
    with pytest.raises(SinalDesatualizado) as erro:
        pular_sinal(repo, estado.sessao.id, "id-B", AGORA)
    assert erro.value.codigo == "stale_sign"
    assert erro.value.estado.sinal_atual.id == "id-A"


class RepoSempreConflita(RepositorioSessaoEmMemoria):
    def __init__(self):
        super().__init__()
        self.chamadas = 0

    def pular_sinal(self, session_id, expected_sign_id, expected_version, agora):
        self.chamadas += 1
        return VersaoMudou(self.estado(session_id))


def test_pular_com_conflito_de_versao_persistente_desiste_depois_de_3():
    repo = RepoSempreConflita()
    repo.adicionar_sinal("A", 1, id="id-A")
    sessao = iniciar_sessao(repo, "aluno", AGORA).estado.sessao
    with pytest.raises(SinalDesatualizado):
        pular_sinal(repo, sessao.id, "id-A", AGORA)
    assert repo.chamadas == 3


def test_posicao_depois_de_avancar():
    repo = repo_com(2)
    sessao = iniciar_sessao(repo, "aluno", AGORA).estado.sessao
    assert posicao_depois_de_avancar(sessao, AGORA) == (1, "active", None)
    ultima = sessao.__class__(**{**sessao.__dict__, "current_position": 1})
    assert posicao_depois_de_avancar(ultima, AGORA) == (2, "finished", AGORA)
