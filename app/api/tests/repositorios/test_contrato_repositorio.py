"""Contrato do RepositorioSessao (AC-1 a AC-5): roda igual no duplo em memória e no SQLite."""

import pytest
from apoio_sessao import agora, nova_tentativa

from librai_tutor import ConfigTutor, abandonar_sessao, estado_sessao, iniciar_sessao, pular_sinal
from librai_tutor.erros import (
    SemSinaisDisponiveis,
    SessaoAtivaExistente,
    SessaoInativa,
    SessaoNaoEncontrada,
    SinalDesatualizado,
)
from librai_tutor.repositorio import Duplicada, Gravada, Pulado, SinalMudou, VersaoMudou


def letras(amb, texto="ABCDEFG"):
    return {c: amb.sinal(c, i + 1) for i, c in enumerate(texto)}


def iniciar(amb, aluno=None, config=None):
    aluno = aluno or amb.aluno()
    return iniciar_sessao(amb.repo, aluno, agora(), config).estado


def gravar(amb, estado, label, conf, client_id, **kw):
    return amb.repo.gravar_tentativa(nova_tentativa(estado, label, conf, client_id, **kw))


def acertar_todos(amb, estado, prefixo="c"):
    for i in range(len(estado.sessao.sign_ids)):
        resultado = gravar(amb, estado, estado.sinal_atual.gloss, 0.95, f"{prefixo}{i}")
        assert isinstance(resultado, Gravada)
        estado = resultado.estado
    return estado


# --- AC-1: iniciar sessão ---


def test_inicia_com_publicados_em_ordem_e_config(amb):
    ids = letras(amb)
    amb.mudar_status(ids["B"], "draft")
    amb.mudar_status(ids["C"], "archived")
    amb.mudar_status(ids["D"], "in_review")
    estado = iniciar(amb)
    sessao = estado.sessao
    assert sessao.status == "active" and sessao.current_position == 0 and sessao.version == 0
    assert sessao.sign_ids == tuple(ids[c] for c in "AEFG")
    assert (sessao.max_attempts_per_sign, sessao.confidence_threshold) == (3, 0.80)
    assert sessao.finished_at is None and sessao.started_at.tzinfo is not None
    assert estado.sinal_atual.id == ids["A"] and estado.sinal_atual.gloss == "A"
    assert (estado.proxima_tentativa, estado.ultima_tentativa) == (1, None)


def test_no_maximo_cinco_sinais(amb):
    letras(amb)
    assert len(iniciar(amb).sessao.sign_ids) == 5


def test_sessao_ativa_e_devolvida(amb):
    letras(amb)
    aluno = amb.aluno()
    primeira = iniciar_sessao(amb.repo, aluno, agora())
    segunda = iniciar_sessao(amb.repo, aluno, agora())
    assert primeira.criada and not segunda.criada
    assert segunda.estado.sessao.id == primeira.estado.sessao.id


def test_criar_segunda_ativa_direto_no_repositorio_e_barrado(amb):
    ids = letras(amb)
    aluno = amb.aluno()
    amb.repo.criar_sessao(aluno, [ids["A"]], ConfigTutor(), agora())
    with pytest.raises(SessaoAtivaExistente):
        amb.repo.criar_sessao(aluno, [ids["B"]], ConfigTutor(), agora())


def test_sem_sinais_publicados(amb):
    amb.sinal("A", 1, status="draft")
    with pytest.raises(SemSinaisDisponiveis):
        iniciar(amb)


def test_proxima_sessao_comeca_pelos_nao_dominados(amb):
    ids = letras(amb)
    aluno = amb.aluno()
    acertar_todos(amb, iniciar(amb, aluno))
    assert amb.repo.sinais_dominados(aluno) == {ids[c] for c in "ABCDE"}
    segunda = iniciar(amb, aluno)
    assert segunda.sessao.sign_ids == tuple(ids[c] for c in "ABCFG")
    assert amb.repo.sinais_dominados(amb.aluno()) == set()


# --- AC-2: gravar tentativa ---


def test_repeat_grava_e_sobe_versao_sem_mudar_posicao(amb):
    letras(amb)
    estado = iniciar(amb)
    resultado = gravar(amb, estado, "A", 0.5, "x1")
    assert isinstance(resultado, Gravada)
    t = resultado.tentativa
    assert (t.decision, t.decision_reason, t.attempt_number) == ("REPEAT", "low_confidence", 1)
    assert (t.recognized_label, t.confidence, t.model_version) == ("A", 0.5, "fake-1")
    assert (t.inference_ms, t.total_ms, t.feedback_source) == (7, 12, "template")
    assert t.feedback_text.startswith("Quase lá") and t.created_at.tzinfo is not None
    novo = resultado.estado
    assert (novo.sessao.version, novo.sessao.current_position) == (1, 0)
    assert novo.proxima_tentativa == 2 and novo.ultima_tentativa == t
    assert amb.resultado(estado.sessao.id, estado.sinal_atual.id) is None


def test_advance_grava_resultado_e_avanca(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    estado = gravar(amb, estado, "B", 0.99, "x1").estado
    estado = gravar(amb, estado, "A", 0.7, "x2").estado
    resultado = gravar(amb, estado, "A", 0.85, "x3")
    assert resultado.tentativa.decision_reason == "correct"
    assert amb.resultado(estado.sessao.id, ids["A"]) == ("mastered", 3, 0.99)
    novo = resultado.estado
    assert (novo.sessao.current_position, novo.sessao.version) == (1, 3)
    assert novo.sinal_atual.id == ids["B"]
    assert (novo.proxima_tentativa, novo.ultima_tentativa) == (1, None)


def test_limite_de_tentativas_grava_not_mastered(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    for i, conf in enumerate([0.3, 0.6]):
        estado = gravar(amb, estado, "B", conf, f"x{i}").estado
    resultado = gravar(amb, estado, "A", 0.4, "x9")
    assert resultado.tentativa.decision_reason == "max_attempts_reached"
    assert amb.resultado(estado.sessao.id, ids["A"]) == ("not_mastered", 3, 0.6)


def test_ultimo_sinal_finaliza_a_sessao(amb):
    letras(amb, "AB")
    final = acertar_todos(amb, iniciar(amb))
    assert final.sessao.status == "finished"
    assert final.sessao.finished_at is not None
    assert final.sessao.current_position == 2
    assert final.sinal_atual is None and final.ultima_tentativa is None


# --- AC-3: conflitos ---


def test_client_attempt_id_repetido_e_duplicada(amb):
    letras(amb)
    estado = iniciar(amb)
    gravada = gravar(amb, estado, "A", 0.5, "x1")
    antes = amb.contagens()
    repetida = gravar(amb, estado, "B", 0.9, "x1")
    assert repetida == Duplicada(gravada.tentativa)
    assert amb.contagens() == antes
    assert estado_sessao(amb.repo, estado.sessao.id).sessao.version == 1


def test_tentativa_por_client_id(amb):
    letras(amb)
    estado = iniciar(amb)
    gravada = gravar(amb, estado, "A", 0.5, "x1").tentativa
    assert amb.repo.tentativa_por_client_id(estado.sessao.id, "x1") == gravada
    assert amb.repo.tentativa_por_client_id(estado.sessao.id, "x2") is None
    assert amb.repo.tentativa_por_client_id("outra-sessao", "x1") is None


def test_reenvio_da_tentativa_que_finalizou_devolve_a_gravada(amb):
    letras(amb, "A")
    estado = iniciar(amb)
    gravada = gravar(amb, estado, "A", 0.9, "fim")
    assert gravada.estado.sessao.status == "finished"
    assert gravar(amb, estado, "A", 0.9, "fim") == Duplicada(gravada.tentativa)


def test_sinal_diferente_do_atual(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    antes = amb.contagens()
    resultado = gravar(amb, estado, "B", 0.9, "x1", expected_sign_id=ids["B"])
    assert isinstance(resultado, SinalMudou)
    assert resultado.estado.sinal_atual.id == ids["A"]
    assert amb.contagens() == antes


def test_versao_diferente_com_mesmo_sinal(amb):
    letras(amb)
    estado = iniciar(amb)
    depois = gravar(amb, estado, "A", 0.5, "x1").estado
    antes = amb.contagens()
    resultado = gravar(amb, estado, "A", 0.5, "x2")  # estado velho: versão 0
    assert isinstance(resultado, VersaoMudou)
    assert resultado.estado == depois
    assert amb.contagens() == antes


def test_sessao_inativa(amb):
    letras(amb)
    estado = iniciar(amb)
    abandonar_sessao(amb.repo, estado.sessao.id, agora())
    with pytest.raises(SessaoInativa) as erro:
        gravar(amb, estado, "A", 0.9, "x1")
    assert erro.value.codigo == "session_not_active"


def test_numero_de_tentativa_fora_de_ordem_e_erro_de_programacao(amb):
    letras(amb)
    estado = iniciar(amb)
    antes = amb.contagens()
    with pytest.raises(ValueError, match="attempt_number"):
        gravar(amb, estado, "A", 0.5, "x1", attempt_number=2)
    assert amb.contagens() == antes


def test_sessao_inexistente(amb):
    with pytest.raises(SessaoNaoEncontrada):
        amb.repo.estado("nao-existe")


# --- AC-4: pular, abandonar e retomar ---


def test_pular_grava_skipped_com_tentativas_feitas(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    estado = gravar(amb, estado, "B", 0.4, "x1").estado
    novo = pular_sinal(amb.repo, estado.sessao.id, ids["A"], agora())
    assert amb.resultado(estado.sessao.id, ids["A"]) == ("skipped", 1, 0.4)
    assert novo.sinal_atual.id == ids["B"] and novo.sessao.current_position == 1


def test_pular_sem_tentativas(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    resultado = amb.repo.pular_sinal(estado.sessao.id, ids["A"], 0, agora())
    assert isinstance(resultado, Pulado)
    assert amb.resultado(estado.sessao.id, ids["A"]) == ("skipped", 0, None)


def test_pular_o_ultimo_finaliza(amb):
    ids = letras(amb, "A")
    estado = iniciar(amb)
    final = pular_sinal(amb.repo, estado.sessao.id, ids["A"], agora())
    assert final.sessao.status == "finished" and final.sessao.finished_at is not None


def test_pular_sinal_errado_e_versao_velha(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    assert isinstance(amb.repo.pular_sinal(estado.sessao.id, ids["B"], 0, agora()), SinalMudou)
    gravar(amb, estado, "A", 0.5, "x1")
    assert isinstance(amb.repo.pular_sinal(estado.sessao.id, ids["A"], 0, agora()), VersaoMudou)
    with pytest.raises(SinalDesatualizado):
        pular_sinal(amb.repo, estado.sessao.id, ids["B"], agora())
    assert amb.contagens() == (1, 0)


def test_pular_sessao_inativa(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    abandonar_sessao(amb.repo, estado.sessao.id, agora())
    with pytest.raises(SessaoInativa):
        amb.repo.pular_sinal(estado.sessao.id, ids["A"], 1, agora())


def test_abandonar(amb):
    letras(amb)
    estado = iniciar(amb)
    abandonada = abandonar_sessao(amb.repo, estado.sessao.id, agora())
    assert abandonada.sessao.status == "abandoned"
    assert abandonada.sessao.finished_at is not None
    assert abandonada.sinal_atual is None
    with pytest.raises(SessaoInativa):
        abandonar_sessao(amb.repo, estado.sessao.id, agora())
    assert amb.repo.sessao_ativa(estado.sessao.student_id) is None


def test_estado_para_retomar(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    estado = gravar(amb, estado, "A", 0.9, "x1").estado
    ultima = gravar(amb, estado, "C", 0.9, "x2").tentativa
    retomado = estado_sessao(amb.repo, estado.sessao.id)
    assert retomado.sinal_atual == estado.sinal_atual
    assert retomado.sinal_atual.id == ids["B"]
    assert retomado.proxima_tentativa == 2
    assert retomado.ultima_tentativa == ultima
    assert retomado.sessao.version == 2


def test_sinal_arquivado_continua_na_sessao_ativa(amb):
    ids = letras(amb)
    estado = iniciar(amb)
    amb.mudar_status(ids["A"], "archived")
    assert estado_sessao(amb.repo, estado.sessao.id).sinal_atual.id == ids["A"]
    assert ids["A"] not in [s.id for s in amb.repo.sinais_publicados()]
    assert isinstance(gravar(amb, estado, "A", 0.9, "x1"), Gravada)
