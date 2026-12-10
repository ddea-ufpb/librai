import itertools
import math

import pytest

from librai_tutor import Decision, RecognitionResult, decide_next

LIMIAR = 0.80
MAX = 3


def resultado(label, confidence):
    return RecognitionResult(label=label, confidence=confidence, model_version="t", inference_ms=1)


def decidir(label, confidence, tentativa=1, maximo=MAX, limiar=LIMIAR, esperado="A"):
    return decide_next(esperado, resultado(label, confidence), tentativa, maximo, limiar)


# --- Uma função por linha da tabela (nomes da rastreabilidade) ---


def test_decide_next_advances_when_label_matches_and_confidence_above_threshold():
    assert decidir("A", 0.95) == Decision("ADVANCE", "correct", "mastered")


def test_decide_next_repeats_on_wrong_label():
    assert decidir("B", 0.99) == Decision("REPEAT", "wrong_sign", None)


def test_decide_next_repeats_on_low_confidence():
    assert decidir("A", 0.50) == Decision("REPEAT", "low_confidence", None)


def test_decide_next_advances_after_max_attempts():
    esperado = Decision("ADVANCE", "max_attempts_reached", "not_mastered")
    assert decidir("B", 0.99, tentativa=MAX) == esperado
    assert decidir("A", 0.50, tentativa=MAX) == esperado


# --- Bordas ---


def test_confianca_igual_ao_limiar_conta_como_suficiente():
    assert decidir("A", LIMIAR) == Decision("ADVANCE", "correct", "mastered")


def test_confianca_logo_abaixo_do_limiar_repete():
    assert decidir("A", math.nextafter(LIMIAR, 0.0)).decision_reason == "low_confidence"


def test_acerto_na_ultima_tentativa_e_mastered():
    assert decidir("A", 0.9, tentativa=MAX) == Decision("ADVANCE", "correct", "mastered")


def test_tentativa_acima_do_maximo_tambem_avanca():
    assert decidir("B", 0.9, tentativa=MAX + 2).decision_reason == "max_attempts_reached"


def test_label_none_e_tratado_como_rotulo_diferente():
    assert decidir(None, 0.0) == Decision("REPEAT", "wrong_sign", None)
    assert decidir(None, 0.0, tentativa=MAX).decision_reason == "max_attempts_reached"


def test_maximo_de_uma_tentativa():
    assert decidir("B", 0.9, tentativa=1, maximo=1).decision_reason == "max_attempts_reached"


def test_mesma_entrada_mesma_saida():
    entrada = ("A", resultado("A", 0.7), 2, MAX, LIMIAR)
    assert {decide_next(*entrada) for _ in range(50)} == {decide_next(*entrada)}


# --- Grade exaustiva contra um oráculo escrito como a tabela da spec ---


def oraculo(rotulo_igual, confianca_ok, ultima):
    if rotulo_igual and confianca_ok:
        return Decision("ADVANCE", "correct", "mastered")  # linha 1
    if ultima:
        return Decision("ADVANCE", "max_attempts_reached", "not_mastered")  # linha 4
    if not rotulo_igual:
        return Decision("REPEAT", "wrong_sign", None)  # linha 2
    return Decision("REPEAT", "low_confidence", None)  # linha 3


@pytest.mark.parametrize("maximo", [1, 2, 3, 5])
def test_grade_exaustiva(maximo):
    rotulos = ["A", "B", None]
    confiancas = [0.0, 0.5, math.nextafter(LIMIAR, 0.0), LIMIAR, 0.9, 1.0]
    for label, conf, tentativa in itertools.product(rotulos, confiancas, range(1, maximo + 1)):
        obtido = decidir(label, conf, tentativa=tentativa, maximo=maximo)
        esperado = oraculo(label == "A", conf >= LIMIAR, tentativa >= maximo)
        assert obtido == esperado, (label, conf, tentativa, maximo)


# --- Entradas inválidas ---


@pytest.mark.parametrize(
    ("kwargs", "campo"),
    [
        ({"attempt_number": 0}, "attempt_number"),
        ({"attempt_number": -1}, "attempt_number"),
        ({"attempt_number": 1.0}, "attempt_number"),
        ({"attempt_number": True}, "attempt_number"),
        ({"max_attempts_per_sign": 0}, "max_attempts_per_sign"),
        ({"confidence_threshold": -0.01}, "confidence_threshold"),
        ({"confidence_threshold": 1.01}, "confidence_threshold"),
        ({"confidence_threshold": float("nan")}, "confidence_threshold"),
        ({"confidence_threshold": "0.8"}, "confidence_threshold"),
        ({"expected_label": ""}, "expected_label"),
        ({"expected_label": None}, "expected_label"),
        ({"recognition": ("A", 0.9)}, "recognition"),
    ],
)
def test_entradas_invalidas_nomeiam_o_campo(kwargs, campo):
    args = {
        "expected_label": "A",
        "recognition": resultado("A", 0.9),
        "attempt_number": 1,
        "max_attempts_per_sign": MAX,
        "confidence_threshold": LIMIAR,
    } | kwargs
    with pytest.raises(ValueError, match=campo):
        decide_next(**args)


@pytest.mark.parametrize("conf", [-0.1, 1.1, float("nan"), float("inf"), "0.9", None, True])
def test_recognition_result_recusa_confianca_invalida(conf):
    with pytest.raises(ValueError, match="confidence"):
        RecognitionResult("A", conf, "t", 1)


@pytest.mark.parametrize("ms", [-1, 1.5, True])
def test_recognition_result_recusa_inference_ms_invalido(ms):
    with pytest.raises(ValueError, match="inference_ms"):
        RecognitionResult("A", 0.9, "t", ms)


def test_recognition_result_aceita_extremos():
    assert RecognitionResult(None, 0, "t", 0).confidence == 0
    assert RecognitionResult("A", 1.0, "t", 0).confidence == 1.0


@pytest.mark.parametrize(
    "args",
    [
        ("WAIT", "correct", "mastered"),
        ("ADVANCE", "hint", "mastered"),
        ("ADVANCE", "correct", "not_mastered"),
        ("ADVANCE", "correct", None),
        ("ADVANCE", "max_attempts_reached", "mastered"),
        ("ADVANCE", "wrong_sign", "not_mastered"),
        ("REPEAT", "wrong_sign", "not_mastered"),
        ("REPEAT", "correct", None),
        ("REPEAT", "max_attempts_reached", None),
    ],
)
def test_decision_recusa_combinacoes_incoerentes(args):
    with pytest.raises(ValueError):
        Decision(*args)
