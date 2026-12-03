---
phase: 01-fundacao
plan: 03
subsystem: infra
tags: [docker, compose, ghcr, github-actions, workflow_run, lifespan]

requires:
  - phase: 01-fundacao/01-01
    provides: workspace uv, CI com job ci-ok, Next.js standalone
  - phase: 01-fundacao/01-02
    provides: conectar (WAL) e aplicar_schema idempotente e seguro entre processos
provides:
  - imagens api (uid 10001) e web (node, standalone)
  - compose.yaml com volume librai-data e portas configuráveis
  - startup da API aplicando o schema em LIBRAI_DB_PATH
  - deploy.yml publicando no GHCR só com CI verde na main
  - scripts/smoke_compose.sh
affects: [fase 2 (acesso ao banco por requisição), fase 5 (assets do MediaPipe em app/web/public), fase 7 (QS-04 roda no Compose)]

tech-stack:
  added: [Docker multi-stage, uv 0.11.11 na imagem, docker/build-push-action v7]
  patterns: [lifespan aplica schema e não segura conexão, deploy por workflow_run com head_sha, latest só no topo da main]

key-files:
  created: [app/api/src/librai_api/config.py, app/api/Dockerfile, app/web/Dockerfile, .dockerignore, compose.yaml, scripts/smoke_compose.sh, .github/workflows/deploy.yml, app/api/tests/test_deploy_workflow.py]
  modified: [app/api/src/librai_api/main.py, app/api/tests/test_app.py]

key-decisions:
  - "Startup aplica o schema e falha se o banco não abre; nenhuma conexão global"
  - "Deploy por workflow_run do CI, checkout do head_sha, permissões só no job"
  - "latest só avança se o head_sha ainda for o topo da main; sha-<commit> sempre"
  - "Portas do host por LIBRAI_API_PORT/LIBRAI_WEB_PORT; smoke em 18000/13000"

patterns-established:
  - "Imagens com build context na raiz e .dockerignore excluindo specs, dados, caches e .env"
  - "Smoke em projeto Compose isolado (librai-smoke) que limpa volume e imagens"
  - "Workflows com teste estático em pytest + injeção de defeitos para provar o teste"

duration: ~1h10
started: 2026-12-03T20:05:00Z
completed: 2026-12-03T21:15:00Z
description: "Imagens Docker de api e web, Compose com volume librai-data e schema aplicado no startup, e publicação no GHCR só com CI verde na main"
type: Summary
about: "LibrAI"
---

# Phase 1 Plan 03: Docker Compose + GHCR Summary

**`docker compose up` sobe api e web com o SQLite no volume `librai-data`. O schema é aplicado no startup, e a API não sobe sem banco. As imagens vão para o GHCR só quando o CI termina verde num push para a `main`, usando exatamente o commit que passou no CI.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~1h10 |
| Tasks | 3 de 3 (qualify PASS) |
| Testes | 90 no total · cobertura de ramos 98,6% |
| Files | 8 criados, 2 modificados |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Imagens constroem | Pass | API roda como `uid=10001(librai)`; `/app` só tem `.venv`; sem `especificacoes/`, `app/web` nem caches. Web roda como `node`, com a saída standalone |
| AC-2: Compose sobe e cria o banco | Pass | `SMOKE OK`: `/healthz` e `/` respondem 200; `user_version=1`, `wal`, 11 tabelas; api `healthy`; `down -v` não deixa volume nem imagem |
| AC-3: Startup idempotente e com falha clara | Pass | Segunda subida não muda `sqlite_master`. Diretório inexistente ou sem escrita levanta `OperationalError` no lifespan. O caminho vem do ambiente no startup, não no import |
| AC-4: Publicação só com CI verde | Pass (estático + real: run 47197719252 publicou `sha-1c9c7bd…` e `latest`) | 8 testes do YAML. Três defeitos injetados (`&&` → `\|\|`, permissão extra, checkout fora do `head_sha`) fazem o teste falhar. A execução real só acontece no primeiro push com `deploy.yml` |

## Accomplishments

- Deploy restrito: só CI `success`, evento `push`, mesmo repositório. Permissões `contents: read` e `packages: write` só no job, nada no workflow. Checkout do `head_sha` sem persistir credenciais.
- `latest` nunca regride: re-executar o CI de um commit antigo republica só a tag `sha-` dele.
- Smoke reproduzível e isolado (projeto `librai-smoke`). Falha em 0,02 s, com mensagem clara, se a porta estiver ocupada.

## Task Commits

Sem commits por task. O commit da fase é feito na transição.

## Files Created/Modified

| File | Change | Purpose |
|------|--------|---------|
| `app/api/src/librai_api/config.py` | Created | `caminho_banco()` (`LIBRAI_DB_PATH`, padrão `/data/librai.db`) |
| `app/api/src/librai_api/main.py` | Modified | `create_app(caminho_banco=None)` com lifespan que aplica o schema |
| `app/api/tests/test_app.py` | Modified | AC-3 (6 testes novos) |
| `app/api/Dockerfile` | Created | multi-stage, uv 0.11.11, `--no-editable`, uid 10001, HEALTHCHECK em Python |
| `app/web/Dockerfile` | Created | multi-stage node:22-alpine, standalone, usuário `node`, HEALTHCHECK |
| `.dockerignore` | Created | specs, dados brutos, caches, `*.db*`, `.env*` |
| `compose.yaml` | Created | api + web, volume `librai-data`, portas configuráveis |
| `scripts/smoke_compose.sh` | Created | AC-2 |
| `.github/workflows/deploy.yml` | Created | AC-4 |
| `app/api/tests/test_deploy_workflow.py` | Created | teste estático do deploy |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /code-review | ✓ | - | medium. 2 achados importantes e 4 menores, todos tratados (um sem mudança: versões confirmadas) |

Skill audit: todas as skills obrigatórias foram invocadas ✓

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 7 | robustez e segurança do deploy |
| Scope additions | 3 | healthcheck do web, testes extras de startup, `persist-credentials: false` |
| Deferred | 3 | ver abaixo |

### Auto-fixed Issues

1. **Porta 3000 ocupada na máquina.** O Compose passou a usar `LIBRAI_API_PORT`/`LIBRAI_WEB_PORT` (padrão 8000/3000). O smoke usa 18000/13000 por padrão, configuráveis com `SMOKE_*`.
2. **Teste de porta travava.** O `/dev/tcp` ficava preso num listener do WSL que não responde. Agora a checagem usa `ss`, com `timeout 2` como reserva.
3. **[review, importante] `latest` regredia.** O passo `topo` consulta `repos/{repo}/commits/main` com o token do job, e `latest` só é publicado se o commit for o topo.
4. **[review, importante] `.env` dentro da imagem.** `.dockerignore` passou a excluir `**/.env` e `**/.env.*`, exceto `.env.example`.
5. **[review] Smoke com valores fixos.** Agora compara com `SCHEMA_VERSION` e com o número de `CREATE TABLE` do `schema.sql`.
6. **[review] Imagens `:smoke` acumulavam.** A limpeza agora as remove.
7. **[review] Bind mount.** O `compose.yaml` documenta que a pasta precisa pertencer ao uid 10001.

### Deferred Items

- **Primeira execução real do deploy:** depende do push com `deploy.yml` na `main`. Conferir no Actions que as duas imagens foram publicadas e que os pacotes ficaram privados (A-03).
- **actionlint não rodou.** A execução via imagem Docker foi negada pela política de permissões. O YAML ficou coberto só pelo teste estático.
- **`ci.yml` usa actions v4 (Node 20 descontinuado).** O plano proibia mexer no `ci.yml`. Atualizar para checkout v7 e setup-node/setup-uv atuais num plano próximo.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| `split()` quebrava as tags que contêm expressões `${{ }}` | `splitlines()` |

## Next Phase Readiness

**Ready:**
- A Fase 2 pode usar `conectar(caminho_banco())` por requisição. O startup garante o schema.
- O Compose é o ambiente de medição de QS-04 (D-06: 4 CPUs, `RECOGNIZER_WORKERS=3`).

**Concerns:**
- A imagem web tem 322 MB. Revisar quando entrarem os assets do MediaPipe (D-05).

**Blockers:**
- None

---
*Phase: 01-fundacao, Plan: 03*
*Completed: 2026-12-03*
