---
phase: 01-fundacao
plan: 02
subsystem: database
tags: [sqlite, wal, ddl, invariantes, pytest, multiprocessing]

requires:
  - phase: 01-fundacao/01-01
    provides: workspace uv, app/api, portão de CI com cobertura >= 80%
provides:
  - librai_api.db (conectar, aplicar_schema, ler_schema, SCHEMA_VERSION)
  - schema.sql idêntico ao DDL de modelo-dados.md (teste de igualdade)
  - 53 testes de invariantes + privacidade do schema
  - scripts/check_integrity.sql (QS-01)
affects: [fase 2 tutor (record_attempt, practice_session), fase 3 captura (attempt), fase 4 catálogo, fase 7 QS-01]

tech-stack:
  added: [sqlite3 stdlib, importlib.resources]
  patterns: [schema versionado por user_version, criação serializada por BEGIN IMMEDIATE, fábricas de teste em módulo importável via pythonpath]

key-files:
  created: [app/api/src/librai_api/db/conexao.py, app/api/src/librai_api/db/schema.sql, app/api/tests/db/fabricas_db.py, app/api/tests/db/test_invariantes.py, scripts/check_integrity.sql]
  modified: [pyproject.toml]

key-decisions:
  - "DDL único em app/api, cópia literal da spec; um teste quebra se a spec e o schema divergirem"
  - "PRAGMAs journal_mode/foreign_keys aplicados na conexão; qualquer outro PRAGMA no schema é erro"
  - "conectar falha se o SQLite não entrar em WAL"
  - "aplicar_schema lê user_version dentro de BEGIN IMMEDIATE (sem corrida entre processos)"

patterns-established:
  - "Toda restrição nova do DDL ganha um caso inválido e um caso de controle válido em test_invariantes.py"
  - "Fábricas de linha válida em fabricas_db.py; extras sobrescrevem via campos.update(extra)"
  - "Conexões em testes sempre fechadas (contextlib.closing / fixture)"

duration: ~45min
started: 2026-11-30T19:30:00Z
completed: 2026-11-30T20:20:00Z
description: "Schema SQLite único, igual ao DDL da spec, aplicado com WAL/FK/busy_timeout de forma idempotente e segura entre processos; 53 invariantes provadas no banco e check_integrity.sql de QS-01"
type: Summary
about: "LibrAI"
---

# Phase 1 Plan 02: Schema SQLite Summary

**Schema SQLite único, igual ao DDL da spec, aplicado com WAL, chaves estrangeiras e busy_timeout. Pode ser aplicado várias vezes e por vários processos ao mesmo tempo sem erro. As invariantes do ADR-0003 e do REQ-11 agora são garantidas pelo banco, e `check_integrity.sql` (QS-01) existe e tem teste.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~45 min |
| Tasks | 3 de 3 (qualify PASS) |
| Testes | 73 no total (66 em app/api/tests/db) · cobertura de ramos 98% |
| Files | 9 criados, 1 modificado |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Schema idêntico à spec | Pass | teste compara linha a linha; mudar `curriculum_order >= 1` na cópia fez o teste falhar apontando a linha |
| AC-2: Conexão e idempotência | Pass | WAL, FK=1, busy_timeout=5000; 11 tabelas e 4 índices nomeados; user_version=1; aplicar duas vezes não muda nada; falha no meio desfaz tudo |
| AC-3: Restrições recusam estado inválido | Pass | 53 casos nas 11 tabelas, com um caso válido de controle por grupo; mensagens do SQLite conferidas (cada recusa vem da restrição testada) |
| AC-4: Privacidade no schema | Pass | nenhuma coluna landmark/image/frame/video/blob fora de reference_media; nenhuma coluna BLOB |
| AC-5: check_integrity.sql | Pass | vazio em banco consistente; acusa só `(id, 3, 1)` da sessão quebrada |

## Accomplishments

- As invariantes de segurança do ADR-0003 (uma sessão ativa, idempotência por `client_attempt_id`, número de tentativa único) passaram a ser recusadas pelo próprio banco.
- O REQ-11 ("nenhuma imagem ou landmark persistido") é verificado por teste: não existe coluna onde guardar esses dados.
- O schema não pode divergir da spec sem o CI falhar.
- A inicialização concorrente é segura: 4 processos criando o schema ao mesmo tempo funcionam (5 de 5 rodadas). Com a versão antiga do código, o mesmo teste falha.

## Task Commits

Nenhum commit (o commit fica com o usuário). Tudo está no working tree.

## Files Created/Modified

| File | Change | Purpose |
|------|--------|---------|
| `app/api/src/librai_api/db/__init__.py` | Created | API pública do banco |
| `app/api/src/librai_api/db/schema.sql` | Created | DDL literal da spec |
| `app/api/src/librai_api/db/conexao.py` | Created | `conectar`, `aplicar_schema` (versionado, sob lock), divisão segura do DDL |
| `app/api/tests/db/conftest.py` | Created | fixture `conn` |
| `app/api/tests/db/fabricas_db.py` | Created | fábricas de linha válida + alvo de multiprocessing |
| `app/api/tests/db/test_schema_igual_spec.py` | Created | AC-1 |
| `app/api/tests/db/test_conexao.py` | Created | AC-2 + corrida, versões, PRAGMAs, WAL |
| `app/api/tests/db/test_invariantes.py` | Created | AC-3, AC-4 |
| `app/api/tests/db/test_integridade.py` | Created | AC-5 |
| `scripts/check_integrity.sql` | Created | consulta de QS-01 |
| `pyproject.toml` | Modified | `pythonpath = ["app/api/tests/db"]` |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /code-review | ✓ | - | medium; 1 importante + 7 menores, todos tratados |

Skill audit: All required skills invoked ✓

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 9 | robustez; nenhuma mudança de escopo |
| Scope additions | 1 | `fabricas_db.py` + `pythonpath` (arquivo fora da lista do plano) |
| Deferred | 2 | ver abaixo |

### Auto-fixed Issues

1. **Importação do conftest:** com `--import-mode=importlib` o `conftest.py` não é importável. As fábricas foram para `fabricas_db.py`, com `pythonpath` no pyproject (T2).
2. **[review, importante] Corrida na criação do schema:** a `user_version` era lida antes do lock. Agora é lida dentro de `BEGIN IMMEDIATE`. Coberto por teste com 4 processos, que falha com o código antigo.
3. **[review] WAL não verificado:** `conectar` agora falha se o modo não for `wal`.
4. **[review] Banco com tabelas e `user_version` 0:** agora gera um erro claro, em vez de "already exists".
5. **[review] Filtro de PRAGMA amplo demais:** agora só pula `journal_mode`/`foreign_keys`; qualquer outro PRAGMA no schema é erro.
6. **[review] Teste de FK podia passar pela razão errada:** a preparação saiu de dentro do `pytest.raises`.
7. **[review] `_turma` com `created_at` duplicado:** passou a seguir o padrão `campos.update(extra)`.
8. **[review] Conexões abertas nos testes:** `contextlib.closing` em todos.
9. **Troca do `executescript`:** ele dá COMMIT implícito e quebraria a transação única. O DDL agora é dividido com `sqlite3.complete_statement`, e um comando incompleto no fim gera erro.

### Deferred Items

- **[review] Cobertura do `check_integrity.sql`:** ele cobre só o invariante posição × resultados definido em QS-01. Uma tentativa REPEAT gravada sem incremento de `version` não é detectada. Isso está documentado no cabeçalho do script. Decidir com o dono da spec se o QS-01 deve ganhar uma segunda consulta (fase 7).
- **Ferramenta ausente:** o `sqlite3` de linha de comando não está instalado na máquina, então o uso documentado (`sqlite3 librai.db < scripts/check_integrity.sql`) não foi exercitado. A consulta foi validada pelo teste em Python.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| O processo filho (spawn) não importava o módulo de teste carregado por importlib | Alvo movido para `fabricas_db` (importável via sys.path herdado) |

## Next Phase Readiness

**Ready:**
- `conectar` + `aplicar_schema` prontos para o `app/api` chamar no startup e para o `record_attempt` (fase 2/3) usar `BEGIN IMMEDIATE`.
- Fábricas de teste reutilizáveis para os testes de serviço.

**Concerns:**
- WAL exige sistema de arquivos com memória compartilhada. O volume Docker (01-03) é ext4/overlay, sem problema; um banco em `/mnt/e` (drvfs) pode falhar.

**Blockers:**
- None

---
*Built with PAUL Framework v1.4 · https://chrisai.cv/skool · https://youtube.com/@chris-ai-systems*
*Phase: 01-fundacao, Plan: 02*
*Completed: 2026-11-30*
