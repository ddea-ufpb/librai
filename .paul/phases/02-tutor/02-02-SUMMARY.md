---
phase: 02-tutor
plan: 02
subsystem: tutor + api
tags: [repositorio, sqlite, begin-immediate, idempotencia, versao-otimista, teste-de-contrato]

requires:
  - phase: 01-fundacao/01-02
    provides: conectar (WAL, foreign_keys), aplicar_schema, fabricas_db, check_integrity.sql
  - phase: 02-tutor/02-01
    provides: RecognitionResult, Decision, Feedback, decide_next, texto_template
provides:
  - librai_tutor.config.ConfigTutor (5, 3, 0,80)
  - librai_tutor.erros (ErroTutor e códigos do OpenAPI; SinalDesatualizado com o estado atual)
  - librai_tutor.repositorio (Protocol RepositorioSessao, tipos, resultados Gravada/Duplicada/SinalMudou/VersaoMudou/Pulado)
  - librai_tutor.sessao (iniciar_sessao, escolher_sinais, pular_sinal, abandonar_sessao, estado_sessao, posicao_depois_de_avancar)
  - librai_tutor.duplos.RepositorioSessaoEmMemoria
  - librai_api.repositorios.RepositorioSessaoSqlite
affects: [02-03 (nó gravar e laço de nova tentativa), fase 3 (submit_attempt, skip_sign, start_session), fase 6 (progresso lê sign_outcome)]

tech-stack:
  added: []
  patterns: [Protocol no módulo + SQLite na API (F2-03), teste de contrato parametrizado duplo × SQLite, BEGIN IMMEDIATE com ROLLBACK em qualquer falha incluindo COMMIT]

key-files:
  created: [modulos/tutor/src/librai_tutor/config.py, erros.py, repositorio.py, sessao.py, duplos.py, modulos/tutor/tests/test_sessao.py, app/api/src/librai_api/repositorios/__init__.py, app/api/src/librai_api/repositorios/sessao_sqlite.py, app/api/tests/repositorios/conftest.py, apoio_sessao.py, test_contrato_repositorio.py, test_sessao_sqlite.py]
  modified: [modulos/tutor/src/librai_tutor/__init__.py, pyproject.toml (pythonpath)]

key-decisions:
  - "Duplicata checada antes do status: reenvio da tentativa que finalizou devolve a gravada (REQ-25)"
  - "Sessão em ordem de curriculum_order depois da escolha (não dominados primeiro)"
  - "pular_sinal lê a versão e tenta 3 vezes; SinalDesatualizado carrega o estado (REQ-26)"
  - "Abandonar também sobe version"
  - "Só UNIQUE de attempt é reclassificado como corrida; demais IntegrityError sobem"

patterns-established:
  - "Ambiente de teste com a mesma interface para duplo e SQLite (conftest de repositorios)"
  - "Concorrência real: threads com conexões próprias sincronizadas por Barrier"
  - "Falha injetada por monkeypatch de método interno ou embrulho da conexão"

duration: ~1h
started: 2026-12-10
completed: 2026-12-10
---

# Phase 2 Plan 02: repositório da sessão de prática — Summary

**Ciclo de vida da sessão com gravação atômica: interface, regras e duplo no tutor; SQLite com `BEGIN IMMEDIATE` na API; o mesmo contrato provado nas duas implementações.**

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Iniciar sessão | Pass | Só published, ≤ 5, config copiada, não dominados primeiro, ativa devolvida (inclusive 2 threads → 1 sessão), `no_signs_available` |
| AC-2: Gravar de forma atômica | Pass | REPEAT sobe versão; ADVANCE grava sign_outcome (attempts_count, best_confidence = máx); último sinal → finished; falha entre INSERT e UPDATE não grava nada |
| AC-3: Conflitos sem gravar | Pass | Duplicada, SinalMudou, VersaoMudou, SessaoInativa; 8 threads na mesma versão → 1 Gravada (8/8 execuções); 8 threads com o mesmo client id → 1 Gravada + 7 Duplicada |
| AC-4: Pular, abandonar, retomar | Pass | skipped com tentativas feitas (0 → best None); último → finished; estado com sinal, próxima tentativa, última tentativa e versão; arquivado segue na sessão ativa (REQ-45) |
| AC-5: Duplo cumpre o contrato | Pass | 27 cenários × 2 implementações; tutor 100% de ramos |

## Verification

- `CI_SKIP_WEB=1 bash scripts/ci.sh` → exit 0; 247 testes; total 99,65%; tutor 100%
- `grep -rn "librai_api\|sqlite3" modulos/tutor/src` vazio
- `git diff --stat -- especificacoes app/api/src/librai_api/db app/api/src/librai_api/main.py` e regras do 02-01 vazios
- `check_integrity.sql` vazio depois de sessão completa (mastered, mastered, not_mastered, skipped, mastered)

## /code-review (4 achados, todos corrigidos com teste de regressão)

| Achado | Correção |
|---|---|
| `except IntegrityError` mascarava FK/PK/CHECK como `VersaoMudou` | Só `UNIQUE constraint failed: attempt.` vai para `_reclassificar`; o resto sobe |
| `_reclassificar` devolvia `SinalMudou` para sessão encerrada | Confere status depois da duplicata → `SessaoInativa` |
| `COMMIT` fora do `try` deixava a conexão em transação se falhasse | COMMIT dentro do `try`; ROLLBACK se `in_transaction` |
| Sinal ausente de `sign` quebrava `_ler_estado` com TypeError | `SinalAusente` (LookupError) com mensagem explícita |

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Ordem de checagem | 1 | Duplicata antes do status (REQ-25) |
| Adiantado do 02-03 | 1 | `SinalDesatualizado` em `erros.py`, com o estado atual |
| Acréscimos | 3 | Resultado `Pulado`; laço de 3 tentativas em `pular_sinal`; `abandonar` sobe versão |
| Não necessário | 1 | `fabricas_db.py` não mudou: o conftest de repositorios semeia os sinais |
| Arquivos extras | 2 | `conftest.py` e `apoio_sessao.py` em `app/api/tests/repositorios`; `pyproject` ganhou esse diretório no `pythonpath` (o `testpaths` já cobria) |

## Next Phase Readiness

**Ready:**
- 02-03 monta `NovaTentativa` (como `apoio_sessao.nova_tentativa`) e trata `VersaoMudou` com o laço de 3 tentativas

**Concerns:**
- `best_confidence` de skipped sem tentativas fica NULL (DDL permite)

**Blockers:**
- None

---
*Phase: 02-tutor, Plan: 02*
*Completed: 2026-12-10*
