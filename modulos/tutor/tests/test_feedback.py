import asyncio
import dataclasses
import logging

import pytest

from librai_tutor import ContextoFeedback, Decision, Feedback, generate_feedback
from librai_tutor.feedback import (
    FEEDBACK_MAX,
    LLM_TIMEOUT,
    TEMPLATE_SEM_ROTULO,
    TEMPLATES,
    redator_do_ambiente,
)

CORRECT = Decision("ADVANCE", "correct", "mastered")
WRONG = Decision("REPEAT", "wrong_sign", None)
LOW = Decision("REPEAT", "low_confidence", None)
MAX = Decision("ADVANCE", "max_attempts_reached", "not_mastered")
TODAS = [CORRECT, WRONG, LOW, MAX]


def gerar(decision, recognized="B", **kwargs):
    return asyncio.run(generate_feedback("A", decision, recognized, 1, 3, **kwargs))


# --- Templates (AC-3) ---


@pytest.mark.parametrize(
    ("decision", "recognized", "texto"),
    [
        (CORRECT, "A", "Isso! Você fez A."),
        (
            WRONG,
            "B",
            "O sistema reconheceu B nesta tentativa. Quer rever o exemplo e tentar de novo?",
        ),
        (LOW, "A", "Quase lá — tente de novo com a mão bem no centro do quadro."),
        (MAX, "B", "Vamos seguir e voltar a A depois."),
        (MAX, None, "Vamos seguir e voltar a A depois."),
        (
            WRONG,
            None,
            "O sistema não reconheceu a letra nesta tentativa. "
            "Quer rever o exemplo e tentar de novo?",
        ),
    ],
)
def test_textos_exatos_por_motivo(decision, recognized, texto):
    assert gerar(decision, recognized) == Feedback(texto, "template")


def test_wrong_sign_com_rotulo_vazio_usa_texto_sem_rotulo():
    assert gerar(WRONG, "").text == TEMPLATE_SEM_ROTULO


def test_nenhum_template_diz_errado():
    textos = [*TEMPLATES.values(), TEMPLATE_SEM_ROTULO]
    assert all("errado" not in t.lower() for t in textos)
    assert all("errado" not in gerar(d, r).text.lower() for d in TODAS for r in ("B", None))


def test_template_respeita_280_caracteres():
    gloss = "X" * 300
    fb = asyncio.run(generate_feedback(gloss, CORRECT, None, 1, 3))
    assert len(fb.text) == FEEDBACK_MAX


def test_constantes():
    assert LLM_TIMEOUT == 3.0
    assert FEEDBACK_MAX == 280


# --- Redator injetado (AC-4) ---


class RedatorFixo:
    def __init__(self, texto):
        self.texto = texto
        self.recebidos = []

    async def redigir(self, contexto):
        self.recebidos.append(contexto)
        return self.texto


class RedatorLento:
    async def redigir(self, contexto):
        await asyncio.sleep(10)
        return "nunca"


class RedatorQueFalha:
    async def redigir(self, contexto):
        raise RuntimeError("caiu")


def test_redator_ok_gera_llm():
    assert gerar(LOW, redator=RedatorFixo("  Mão mais ao centro.  ")) == Feedback(
        "Mão mais ao centro.", "llm"
    )


def test_redator_truncado_a_280():
    fb = gerar(LOW, redator=RedatorFixo("y" * 500))
    assert fb == Feedback("y" * FEEDBACK_MAX, "llm")


def test_redator_lento_cai_no_template(caplog):
    with caplog.at_level(logging.WARNING, logger="librai_tutor.feedback"):
        fb = gerar(LOW, redator=RedatorLento(), tempo_limite=0.05)
    assert fb == Feedback(TEMPLATES["low_confidence"], "template")
    assert "passou de" in caplog.text


def test_redator_com_excecao_cai_no_template(caplog):
    with caplog.at_level(logging.WARNING, logger="librai_tutor.feedback"):
        fb = gerar(CORRECT, "A", redator=RedatorQueFalha())
    assert fb == Feedback("Isso! Você fez A.", "template")
    assert "RuntimeError" in caplog.text


@pytest.mark.parametrize("texto", ["", "   ", None, 42])
def test_redator_texto_vazio_ou_invalido_cai_no_template(texto):
    assert gerar(MAX, redator=RedatorFixo(texto)).source == "template"


def test_redator_recebe_so_os_seis_campos():
    espiao = RedatorFixo("ok")
    asyncio.run(generate_feedback("A", WRONG, "B", 2, 3, redator=espiao))
    (contexto,) = espiao.recebidos
    assert isinstance(contexto, ContextoFeedback)
    assert [f.name for f in dataclasses.fields(contexto)] == [
        "gloss",
        "decision",
        "decision_reason",
        "recognized_gloss",
        "attempt_number",
        "max_attempts_per_sign",
    ]
    assert contexto == ContextoFeedback("A", "REPEAT", "wrong_sign", "B", 2, 3)


# --- Seleção do redator pelo ambiente ---


def test_redator_do_ambiente_ausente(monkeypatch):
    monkeypatch.delenv("LIBRAI_LLM_PROVIDER", raising=False)
    assert redator_do_ambiente() is None


@pytest.mark.parametrize("valor", ["none", " none ", ""])
def test_redator_do_ambiente_none(monkeypatch, valor):
    monkeypatch.setenv("LIBRAI_LLM_PROVIDER", valor)
    assert redator_do_ambiente() is None


@pytest.mark.parametrize("valor", ["local", "api"])
def test_redator_do_ambiente_llm_ainda_nao_existe(monkeypatch, valor):
    monkeypatch.setenv("LIBRAI_LLM_PROVIDER", valor)
    with pytest.raises(NotImplementedError, match="C-07"):
        redator_do_ambiente()


def test_redator_do_ambiente_valor_desconhecido(monkeypatch):
    monkeypatch.setenv("LIBRAI_LLM_PROVIDER", "openai")
    with pytest.raises(ValueError, match="LIBRAI_LLM_PROVIDER"):
        redator_do_ambiente()


# --- Feedback ---


@pytest.mark.parametrize(
    ("texto", "fonte"), [("", "template"), ("  ", "llm"), ("x" * 281, "llm"), ("ok", "humano")]
)
def test_feedback_recusa_invalido(texto, fonte):
    with pytest.raises(ValueError):
        Feedback(texto, fonte)
