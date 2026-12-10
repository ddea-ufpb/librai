#!/usr/bin/env bash
# CI local do LibrAI: as mesmas verificações do GitHub Actions (.github/workflows/ci.yml).
#   bash scripts/ci.sh                 roda tudo
#   CI_SKIP_WEB=1 bash scripts/ci.sh   pula o app web (iteração rápida no Python)
#   OPENAPI_PATH=arquivo               valida outro openapi.yaml (usado na prova de falha)
# O repositório tem core.filemode=false (WSL); no commit, gravar o bit executável com
#   git add --chmod=+x scripts/ci.sh
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"
OPENAPI_PATH="${OPENAPI_PATH:-especificacoes/diogo-carvalho/arquitetura/contratos/openapi.yaml}"

estagio() { printf '\n== %s ==\n' "$1"; }

estagio "python: instalar (uv sync --frozen)"
uv sync --all-packages --frozen

estagio "python: lint (ruff)"
uv run ruff check .
uv run ruff format --check .

estagio "python: testes + cobertura de ramos >= 80%"
uv run pytest --cov --cov-branch --cov-report=term-missing --cov-fail-under=80 -q

estagio "python: cobertura de ramos do tutor >= 90% (QS-05, F2-05)"
uv run coverage report --include="*/librai_tutor/*" --fail-under=90 --show-missing

estagio "spec: openapi-spec-validator"
uv run openapi-spec-validator "$OPENAPI_PATH"

if [[ "${CI_SKIP_WEB:-0}" == "1" ]]; then
  estagio "web: PULADO (CI_SKIP_WEB=1)"
else
  estagio "web: instalar, lint, tipos, build"
  (
    cd app/web
    npm ci
    npm run lint
    npm run typecheck
    npm run build
  )
fi

estagio "CI OK"
