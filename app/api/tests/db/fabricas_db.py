"""Fábricas de linhas válidas para os testes do schema (importadas via pythonpath)."""

import sqlite3
import uuid
from contextlib import closing
from datetime import UTC, datetime


def agora() -> str:
    return datetime.now(UTC).isoformat()


def novo_id() -> str:
    return str(uuid.uuid4())


def inserir(conn: sqlite3.Connection, tabela: str, **campos) -> dict:
    colunas = ", ".join(campos)
    marcas = ", ".join("?" for _ in campos)
    conn.execute(f"INSERT INTO {tabela} ({colunas}) VALUES ({marcas})", tuple(campos.values()))
    return campos


def usuario(conn, **extra) -> dict:
    campos = dict(
        id=novo_id(),
        email=f"{novo_id()}@exemplo.org",
        password_hash="argon2id$hash",
        display_name="Aluno Teste",
        role="student",
        created_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "user_account", **campos)


def sinal(conn, autor_id: str, **extra) -> dict:
    campos = dict(
        id=novo_id(),
        gloss="LETRA-B",
        regional_variant="Nacional",
        recognizer_label="B",
        curriculum_order=1,
        source_credit="Curadoria LibrAI",
        created_by=autor_id,
        updated_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "sign", **campos)


def sessao(conn, aluno_id: str, sign_ids: str = "[]", **extra) -> dict:
    campos = dict(
        id=novo_id(),
        student_id=aluno_id,
        status="active",
        sign_ids=sign_ids,
        max_attempts_per_sign=3,
        confidence_threshold=0.8,
        started_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "practice_session", **campos)


def tentativa(conn, sessao_id: str, sinal_id: str, **extra) -> dict:
    campos = dict(
        id=novo_id(),
        session_id=sessao_id,
        sign_id=sinal_id,
        client_attempt_id=novo_id(),
        attempt_number=1,
        recognized_label="B",
        confidence=0.95,
        decision="ADVANCE",
        decision_reason="correct",
        feedback_text="Isso! Você fez LETRA-B.",
        feedback_source="template",
        model_version="fake",
        inference_ms=10,
        total_ms=20,
        created_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "attempt", **campos)


def resultado(conn, sessao_id: str, sinal_id: str, **extra) -> dict:
    campos = dict(
        session_id=sessao_id,
        sign_id=sinal_id,
        outcome="mastered",
        attempts_count=1,
        best_confidence=0.95,
        decided_at=agora(),
    )
    campos.update(extra)
    return inserir(conn, "sign_outcome", **campos)


def aplicar_schema_em_processo(caminho: str, fila) -> None:
    """Alvo de multiprocessing (precisa ser importável pelo filho em modo spawn)."""
    from librai_api.db import aplicar_schema, conectar

    try:
        with closing(conectar(caminho)) as conn:
            fila.put(("ok", aplicar_schema(conn)))
    except Exception as erro:  # noqa: BLE001 - o teste precisa ver qualquer falha do filho
        fila.put(("erro", repr(erro)))
