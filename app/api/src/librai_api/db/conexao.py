"""Conexão SQLite configurada conforme o ADR-0005 e aplicação versionada do schema.

O ``schema.sql`` é cópia literal do DDL de ``contratos/modelo-dados.md`` e começa com
``PRAGMA journal_mode`` e ``PRAGMA foreign_keys``. ``journal_mode`` não pode mudar dentro de
uma transação, e ``foreign_keys`` vale por conexão; por isso os dois são aplicados em
``conectar`` e só essas duas linhas são puladas em ``aplicar_schema``. Qualquer outro PRAGMA
no schema é erro explícito, para nada da spec ser ignorado em silêncio.

Versionamento por ``PRAGMA user_version``: 0 = banco vazio, ``SCHEMA_VERSION`` = atual.
Versões intermediárias exigirão migrações próprias (não o DDL completo) quando existirem.
"""

import sqlite3
import time
from importlib.resources import files
from pathlib import Path

SCHEMA_VERSION = 1
BUSY_TIMEOUT_MS = 5000
PRAGMAS_DA_CONEXAO = ("PRAGMA JOURNAL_MODE", "PRAGMA FOREIGN_KEYS")


def ler_schema() -> str:
    return files("librai_api.db").joinpath("schema.sql").read_text(encoding="utf-8")


def conectar(caminho: str | Path) -> sqlite3.Connection:
    # isolation_level=None: autocommit; as transações são abertas explicitamente com
    # BEGIN IMMEDIATE (ADR-0005), nunca implicitamente pelo módulo sqlite3.
    conn = sqlite3.connect(caminho, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
        modo = _ativar_wal(conn)
        if str(modo).lower() != "wal":
            # SQLite mantém o modo anterior sem erro quando não consegue usar WAL
            # (":memory:", sistema de arquivos sem memória compartilhada).
            raise RuntimeError(f"SQLite não entrou em WAL (modo atual: {modo}); ver ADR-0005.")
    except BaseException:
        conn.close()
        raise
    return conn


def _ativar_wal(conn: sqlite3.Connection) -> str:
    """Coloca o banco em WAL, repetindo enquanto outro processo segura o lock.

    A troca de ``journal_mode`` exige lock exclusivo e o SQLite devolve "database is locked"
    sem consultar o ``busy_timeout``. Isso acontece quando vários processos abrem ao mesmo
    tempo um banco novo. O WAL é persistente no arquivo: depois que um processo troca, os
    outros já encontram ``wal`` e não disputam mais.
    """
    prazo = time.monotonic() + BUSY_TIMEOUT_MS / 1000
    espera = 0.005
    while True:
        try:
            return conn.execute("PRAGMA journal_mode = WAL").fetchone()[0]
        except sqlite3.OperationalError as erro:
            if "locked" not in str(erro) or time.monotonic() + espera > prazo:
                raise
            time.sleep(espera)
            espera = min(espera * 2, 0.1)


def _ddl_sem_pragmas_da_conexao(schema: str) -> str:
    linhas = []
    for linha in schema.splitlines():
        normalizada = " ".join(linha.strip().upper().split())
        if normalizada.startswith(PRAGMAS_DA_CONEXAO):
            continue
        if normalizada.startswith("PRAGMA"):
            raise RuntimeError(f"PRAGMA não suportado no schema: {linha.strip()!r}")
        linhas.append(linha)
    return "\n".join(linhas)


def _tem_tabelas(conn: sqlite3.Connection) -> bool:
    linha = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
    ).fetchone()
    return linha is not None


def aplicar_schema(conn: sqlite3.Connection) -> int:
    """Cria o schema se o banco estiver vazio; não faz nada se já estiver na versão atual.

    A versão é lida já dentro de ``BEGIN IMMEDIATE``: dois processos iniciando juntos sobre um
    banco novo serializam no lock de escrita, e o segundo encontra a versão já gravada.
    """
    ddl = _ddl_sem_pragmas_da_conexao(ler_schema())
    conn.execute("BEGIN IMMEDIATE")
    try:
        versao = conn.execute("PRAGMA user_version").fetchone()[0]
        if versao == SCHEMA_VERSION:
            conn.execute("COMMIT")
            return versao
        if versao > SCHEMA_VERSION:
            raise RuntimeError(
                f"Banco na versão {versao}, mais nova que a suportada ({SCHEMA_VERSION})."
            )
        if versao == 0 and _tem_tabelas(conn):
            raise RuntimeError(
                "Banco com tabelas e user_version = 0: criado fora de aplicar_schema. "
                "Recrie o banco ou ajuste user_version após conferir o schema."
            )
        # Sem executescript: ele faz COMMIT implícito e quebraria a transação.
        for comando in _comandos(ddl):
            conn.execute(comando)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    return SCHEMA_VERSION


def _comandos(ddl: str) -> list[str]:
    """Divide o DDL em comandos completos, respeitando ';' dentro de literais e comentários."""
    comandos, atual = [], []
    for linha in ddl.splitlines(keepends=True):
        atual.append(linha)
        trecho = "".join(atual)
        if sqlite3.complete_statement(trecho):
            if trecho.strip():
                comandos.append(trecho)
            atual = []
    resto = "".join(atual).strip()
    if resto and not all(
        linha.strip().startswith("--") or not linha.strip() for linha in resto.splitlines()
    ):
        raise RuntimeError(f"Comando SQL incompleto no fim do schema: {resto[:80]!r}")
    return comandos
