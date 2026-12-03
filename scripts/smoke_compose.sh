#!/usr/bin/env bash
# Sobe o Compose num projeto isolado (librai-smoke), confere saúde e banco, e derruba tudo.
#
# Uso: bash scripts/smoke_compose.sh
# Portas no host: SMOKE_API_PORT (18000) e SMOKE_WEB_PORT (13000), diferentes das de
# desenvolvimento para não colidir com um Compose ou servidor já rodando.
# Ao versionar: git add --chmod=+x scripts/smoke_compose.sh (core.filemode=false no WSL).
set -euo pipefail

cd "$(dirname "$0")/.."

PROJETO=librai-smoke
export LIBRAI_API_PORT="${SMOKE_API_PORT:-18000}"
export LIBRAI_WEB_PORT="${SMOKE_WEB_PORT:-13000}"
export LIBRAI_TAG=smoke
compose=(docker compose -p "$PROJETO")

porta_ocupada() {
  # ss vê qualquer listener local; sem ss, tenta conectar com prazo (um listener que não
  # responde, como um encaminhamento do WSL, não pode travar o script).
  if command -v ss >/dev/null 2>&1; then
    ss -Hltn "sport = :$1" | grep -q .
  else
    timeout 2 bash -c "exec 3<>/dev/tcp/127.0.0.1/$1" 2>/dev/null
  fi
}

for porta in "$LIBRAI_API_PORT" "$LIBRAI_WEB_PORT"; do
  if porta_ocupada "$porta"; then
    echo "ERRO: porta $porta já está em uso. Libere-a ou escolha outra com SMOKE_API_PORT/SMOKE_WEB_PORT." >&2
    exit 1
  fi
done

limpar() {
  "${compose[@]}" down -v --remove-orphans >/dev/null 2>&1 || true
  docker image rm ghcr.io/ddea-ufpb/librai-api:smoke ghcr.io/ddea-ufpb/librai-web:smoke \
    >/dev/null 2>&1 || true
}
trap limpar EXIT

echo "== build + up =="
"${compose[@]}" up -d --build --wait --wait-timeout 180

echo "== HTTP =="
curl -fsS "http://127.0.0.1:$LIBRAI_API_PORT/healthz"
echo
curl -fsS -o /dev/null -w "web / -> %{http_code}\n" "http://127.0.0.1:$LIBRAI_WEB_PORT/"

echo "== banco no volume =="
"${compose[@]}" exec -T api python - <<'PY'
import re
import sqlite3

from librai_api.db import SCHEMA_VERSION, ler_schema

esperadas = len(re.findall(r"^CREATE TABLE ", ler_schema(), flags=re.MULTILINE))
conn = sqlite3.connect("file:/data/librai.db?mode=ro", uri=True)
versao = conn.execute("PRAGMA user_version").fetchone()[0]
modo = conn.execute("PRAGMA journal_mode").fetchone()[0]
tabelas = conn.execute(
    "SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
).fetchone()[0]
print(f"user_version={versao} journal_mode={modo} tabelas={tabelas}")
assert (versao, modo, tabelas) == (SCHEMA_VERSION, "wal", esperadas), "banco fora do esperado"
PY

echo "== saúde no Compose =="
estado=$(docker inspect --format '{{.State.Health.Status}}' "$("${compose[@]}" ps -q api)")
echo "api: $estado"
[ "$estado" = healthy ]

echo "SMOKE OK"
