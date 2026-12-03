"""AC-3 e AC-4: o banco recusa estados inválidos e não tem onde guardar imagem ou landmarks.

Cada grupo tem um caso válido de controle, para provar que a recusa vem da restrição testada
e não de um campo obrigatório esquecido no teste.
"""

import sqlite3

import pytest
from fabricas_db import agora, inserir, novo_id, resultado, sessao, sinal, tentativa, usuario

recusa = pytest.raises(sqlite3.IntegrityError)


# ---------------------------------------------------------------- user_account


def test_usuario_valido(conn):
    usuario(conn)


def test_email_repetido_sem_diferenciar_maiusculas(conn):
    usuario(conn, email="maria@exemplo.org")
    with recusa:
        usuario(conn, email="MARIA@Exemplo.org")


@pytest.mark.parametrize(
    "campos",
    [
        pytest.param({"role": "superuser"}, id="role-fora-do-enum"),
        pytest.param({"status": "banned"}, id="status-fora-do-enum"),
        pytest.param({"display_name": "A"}, id="display_name-1-caractere"),
        pytest.param({"display_name": "A" * 61}, id="display_name-61-caracteres"),
    ],
)
def test_usuario_invalido(conn, campos):
    with recusa:
        usuario(conn, **campos)


def test_display_name_nos_limites_aceito(conn):
    usuario(conn, display_name="Al")
    usuario(conn, display_name="A" * 60)


# ---------------------------------------------------------------- consent


def _consentimento(conn, user_id, **extra):
    campos = dict(
        id=novo_id(),
        user_id=user_id,
        kind="camera_processing",
        terms_version="1",
        granted_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "consent", **campos)


def test_dois_consentimentos_vigentes_recusado(conn):
    aluno = usuario(conn)
    _consentimento(conn, aluno["id"])
    with recusa:
        _consentimento(conn, aluno["id"])


def test_revogado_e_novo_vigente_aceito(conn):
    aluno = usuario(conn)
    _consentimento(conn, aluno["id"], revoked_at=agora())
    _consentimento(conn, aluno["id"])


def test_consentimento_de_tipo_desconhecido_recusado(conn):
    aluno = usuario(conn)
    with recusa:
        _consentimento(conn, aluno["id"], kind="microphone")


# ---------------------------------------------------------------- class_group / enrollment


def _turma(conn, professor_id, **extra):
    campos = dict(
        id=novo_id(),
        name="Turma A",
        teacher_id=professor_id,
        invite_code="ABCD2345",
        created_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "class_group", **campos)


def test_invite_code_repetido_sem_diferenciar_maiusculas(conn):
    prof = usuario(conn, role="teacher")
    _turma(conn, prof["id"], invite_code="ABCD2345")
    with recusa:
        _turma(conn, prof["id"], invite_code="abcd2345")


def test_nome_de_turma_curto_recusado(conn):
    prof = usuario(conn, role="teacher")
    with recusa:
        _turma(conn, prof["id"], name="AB")


def test_matricula_duplicada_recusada(conn):
    prof = usuario(conn, role="teacher")
    aluno = usuario(conn)
    turma = _turma(conn, prof["id"])
    inserir(
        conn, "class_enrollment", class_id=turma["id"], student_id=aluno["id"], joined_at=agora()
    )
    with recusa:
        inserir(
            conn,
            "class_enrollment",
            class_id=turma["id"],
            student_id=aluno["id"],
            joined_at=agora(),
        )


# ---------------------------------------------------------------- sign


def test_sinal_valido(conn):
    sinal(conn, usuario(conn, role="admin")["id"])


@pytest.mark.parametrize(
    "campos",
    [
        pytest.param({"gloss": "Letra-B"}, id="gloss-com-minusculas"),
        pytest.param({"curriculum_order": 0}, id="curriculum_order-zero"),
        pytest.param({"status": "deleted"}, id="status-fora-do-enum"),
        pytest.param({"regional_variant": None}, id="regional_variant-nulo"),
        pytest.param({"source_credit": None}, id="source_credit-nulo"),
    ],
)
def test_sinal_invalido(conn, campos):
    admin = usuario(conn, role="admin")
    with recusa:
        sinal(conn, admin["id"], **campos)


# ---------------------------------------------------------------- reference_media


def _referencia(conn, sinal_id, admin_id, **extra):
    campos = dict(
        id=novo_id(),
        sign_id=sinal_id,
        storage_path="media/x.mp4",
        mime_type="video/mp4",
        size_bytes=1024,
        license="CC BY 4.0",
        author_credit="Intérprete",
        consent_confirmed=1,
        uploaded_by=admin_id,
        uploaded_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "reference_media", **campos)


def test_referencia_valida_no_limite_de_tamanho(conn):
    admin = usuario(conn, role="admin")
    s = sinal(conn, admin["id"])
    _referencia(conn, s["id"], admin["id"], size_bytes=52428800, mime_type="video/webm")


def test_segunda_referencia_do_mesmo_sinal_recusada(conn):
    admin = usuario(conn, role="admin")
    s = sinal(conn, admin["id"])
    _referencia(conn, s["id"], admin["id"])
    with recusa:
        _referencia(conn, s["id"], admin["id"])


@pytest.mark.parametrize(
    "campos",
    [
        pytest.param({"mime_type": "image/png"}, id="mime-imagem"),
        pytest.param({"size_bytes": 52428801}, id="acima-de-50MB"),
        pytest.param({"consent_confirmed": 2}, id="consent_confirmed-2"),
        pytest.param({"license": None}, id="licenca-nula"),
    ],
)
def test_referencia_invalida(conn, campos):
    admin = usuario(conn, role="admin")
    s = sinal(conn, admin["id"])
    with recusa:
        _referencia(conn, s["id"], admin["id"], **campos)


# ---------------------------------------------------------------- practice_session (REQ-15)


def test_segunda_sessao_ativa_do_mesmo_aluno_recusada(conn):
    aluno = usuario(conn)
    sessao(conn, aluno["id"])
    with recusa:
        sessao(conn, aluno["id"])


def test_sessao_finalizada_e_nova_ativa_aceita(conn):
    aluno = usuario(conn)
    sessao(conn, aluno["id"], status="finished", finished_at=agora())
    sessao(conn, aluno["id"], status="abandoned", finished_at=agora())
    sessao(conn, aluno["id"])


def test_status_de_sessao_fora_do_enum_recusado(conn):
    with recusa:
        sessao(conn, usuario(conn)["id"], status="paused")


# ---------------------------------------------------------------- attempt (REQ-25, ADR-0003)


@pytest.fixture
def sessao_com_sinal(conn):
    admin = usuario(conn, role="admin")
    s = sinal(conn, admin["id"])
    ses = sessao(conn, usuario(conn)["id"], sign_ids=f'["{s["id"]}"]')
    return ses["id"], s["id"]


def test_tentativa_valida(conn, sessao_com_sinal):
    tentativa(conn, *sessao_com_sinal)


def test_client_attempt_id_repetido_na_sessao_recusado(conn, sessao_com_sinal):
    tentativa(conn, *sessao_com_sinal, client_attempt_id="mesmo", attempt_number=1)
    with recusa:
        tentativa(conn, *sessao_com_sinal, client_attempt_id="mesmo", attempt_number=2)


def test_numero_de_tentativa_repetido_recusado(conn, sessao_com_sinal):
    tentativa(conn, *sessao_com_sinal, attempt_number=1)
    with recusa:
        tentativa(conn, *sessao_com_sinal, attempt_number=1)


def test_tentativas_sequenciais_aceitas(conn, sessao_com_sinal):
    for numero in (1, 2, 3):
        tentativa(conn, *sessao_com_sinal, attempt_number=numero)


@pytest.mark.parametrize(
    "campos",
    [
        pytest.param({"confidence": 1.01}, id="confidence-acima-de-1"),
        pytest.param({"confidence": -0.01}, id="confidence-negativa"),
        pytest.param({"attempt_number": 0}, id="attempt_number-zero"),
        pytest.param({"decision": "SKIP"}, id="decision-fora-do-enum"),
        pytest.param({"decision_reason": "unknown"}, id="decision_reason-fora-do-enum"),
        pytest.param({"feedback_text": "x" * 281}, id="feedback_text-281"),
        pytest.param({"feedback_source": "human"}, id="feedback_source-fora-do-enum"),
    ],
)
def test_tentativa_invalida(conn, sessao_com_sinal, campos):
    with recusa:
        tentativa(conn, *sessao_com_sinal, **campos)


def test_feedback_text_com_280_aceito(conn, sessao_com_sinal):
    tentativa(conn, *sessao_com_sinal, feedback_text="x" * 280)


# ---------------------------------------------------------------- sign_outcome


def test_segundo_resultado_do_mesmo_sinal_recusado(conn, sessao_com_sinal):
    resultado(conn, *sessao_com_sinal)
    with recusa:
        resultado(conn, *sessao_com_sinal, outcome="skipped")


def test_outcome_fora_do_enum_recusado(conn, sessao_com_sinal):
    with recusa:
        resultado(conn, *sessao_com_sinal, outcome="not_reached")


# ---------------------------------------------------------------- content_report (REQ-35, REQ-46)


def _reporte(conn, sinal_id, aluno_id, **extra):
    campos = dict(
        id=novo_id(),
        sign_id=sinal_id,
        reporter_id=aluno_id,
        reason="regional_variant",
        created_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "content_report", **campos)


@pytest.fixture
def sinal_e_aluno(conn):
    admin = usuario(conn, role="admin")
    return sinal(conn, admin["id"])["id"], usuario(conn)["id"]


def test_segundo_reporte_aberto_recusado(conn, sinal_e_aluno):
    _reporte(conn, *sinal_e_aluno)
    with recusa:
        _reporte(conn, *sinal_e_aluno)


def test_reporte_resolvido_e_novo_aberto_aceito(conn, sinal_e_aluno):
    _reporte(conn, *sinal_e_aluno, status="resolved", resolution_note="Corrigido.")
    _reporte(conn, *sinal_e_aluno)


@pytest.mark.parametrize(
    "campos",
    [
        pytest.param({"status": "resolved"}, id="resolvido-sem-nota"),
        pytest.param({"status": "dismissed"}, id="descartado-sem-nota"),
        pytest.param({"comment": "x" * 501}, id="comentario-501"),
        pytest.param({"reason": "spam"}, id="reason-fora-do-enum"),
    ],
)
def test_reporte_invalido(conn, sinal_e_aluno, campos):
    with recusa:
        _reporte(conn, *sinal_e_aluno, **campos)


# ---------------------------------------------------------------- chaves estrangeiras


@pytest.mark.parametrize(
    "tabela",
    ["attempt", "practice_session", "consent"],
)
def test_fk_para_id_inexistente_recusada(conn, tabela):
    inexistente = novo_id()
    if tabela == "attempt":
        sinal_id = sinal(conn, usuario(conn, role="admin")["id"])["id"]
        with recusa:
            tentativa(conn, inexistente, sinal_id)
    elif tabela == "practice_session":
        with recusa:
            sessao(conn, inexistente)
    else:
        with recusa:
            _consentimento(conn, inexistente)


# ---------------------------------------------------------------- AC-4: privacidade no schema

PROIBIDOS = ("landmark", "image", "imagem", "frame", "video", "blob")


def _colunas(conn):
    tabelas = [
        linha["name"]
        for linha in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    ]
    for tabela in tabelas:
        for coluna in conn.execute(f"PRAGMA table_info({tabela})"):
            yield tabela, coluna["name"], coluna["type"]


def test_nenhuma_coluna_para_imagem_ou_landmarks(conn):
    suspeitas = [
        (tabela, nome)
        for tabela, nome, _ in _colunas(conn)
        if tabela != "reference_media" and any(p in nome.lower() for p in PROIBIDOS)
    ]
    assert suspeitas == []


def test_nenhuma_coluna_blob(conn):
    assert [(t, n) for t, n, tipo in _colunas(conn) if "BLOB" in tipo.upper()] == []
