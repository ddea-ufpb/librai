"""AC-1: o schema.sql do pacote é cópia literal do DDL da spec."""

import re
from pathlib import Path

from librai_api.db import ler_schema

SPEC = (
    Path(__file__).resolve().parents[4]
    / "especificacoes/diogo-carvalho/arquitetura/contratos/modelo-dados.md"
)


def _normalizar(texto: str) -> list[str]:
    return [linha.rstrip() for linha in texto.strip().splitlines()]


def ddl_da_spec(markdown: str) -> str:
    achado = re.search(r"## 3\. DDL \(SQLite\)\s*```sql\n(.*?)\n```", markdown, re.S)
    assert achado, "bloco ```sql da seção '## 3. DDL (SQLite)' não encontrado na spec"
    return achado.group(1)


def test_schema_igual_ao_ddl_da_spec():
    spec = ddl_da_spec(SPEC.read_text(encoding="utf-8"))
    assert _normalizar(ler_schema()) == _normalizar(spec)
