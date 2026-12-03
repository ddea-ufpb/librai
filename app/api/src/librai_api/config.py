"""Configuração lida do ambiente.

Só o que já é usado. Os outros parâmetros (``LIBRAI_LLM_PROVIDER``, ``RECOGNIZER_WORKERS`` etc.)
entram junto com o código que os consome.
"""

import os
from pathlib import Path

CAMINHO_BANCO_PADRAO = Path("/data/librai.db")


def caminho_banco() -> Path:
    """Caminho do SQLite: ``LIBRAI_DB_PATH`` ou ``/data/librai.db`` (volume ``librai-data``)."""
    valor = os.environ.get("LIBRAI_DB_PATH", "").strip()
    return Path(valor) if valor else CAMINHO_BANCO_PADRAO
