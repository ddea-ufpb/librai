"""Banco SQLite único do LibrAI (ADR-0005): schema e conexão."""

from librai_api.db.conexao import SCHEMA_VERSION, aplicar_schema, conectar, ler_schema

__all__ = ["SCHEMA_VERSION", "aplicar_schema", "conectar", "ler_schema"]
