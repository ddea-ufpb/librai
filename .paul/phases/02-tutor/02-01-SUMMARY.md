---
phase: 02-tutor
plan: 01
subsystem: tutor
tags: [decide_next, feedback, templates, cobertura, ci]

requires:
  - phase: 01-fundacao/01-01
    provides: workspace uv, pytest com filterwarnings=error, CI com job ci-ok
provides:
  - librai_tutor.contratos (RecognitionResult, Decision, Feedback, validar_fracao)
  - librai_tutor.decisao.decide_next (função pura, tabela §3)
  - librai_tutor.feedback (TEMPLATES, generate_feedback, Redator, ContextoFeedback, redator_do_ambiente)
  - portão de cobertura de ramos ≥ 90% para librai_tutor (ci.sh e ci.yml)
affects: [02-02 (NovaTentativa usa Decision/Feedback/RecognitionResult), 02-03 (nós decidir e redigir), fase 3 (captura devolve RecognitionResult)]

tech-stack:
  added: []
  patterns: [dataclasses frozen com validação em __post_init__, oráculo da tabela em teste exaustivo, redator injetado com asyncio.wait_for e fallback]

key-files:
  created: [modulos/tutor/src/librai_tutor/contratos.py, modulos/tutor/src/librai_tutor/decisao.py, modulos/tutor/src/librai_tutor/feedback.py, modulos/tutor/tests/test_decisao.py, modulos/tutor/tests/test_feedback.py]
  modified: [modulos/tutor/src/librai_tutor/__init__.py, scripts/ci.sh, .github/workflows/ci.yml, especificacoes/ACOMODACOES.md (UNIFY)]

key-decisions:
  - "label None = rótulo diferente; texto próprio de wrong_sign sem rótulo"
  - "Decision valida coerência (correct↔mastered, max_attempts_reached↔not_mastered, outcome só em ADVANCE)"
  - "Feedback recusa texto vazio e > 280; templates também truncados a 280"
  - "LIBRAI_LLM_PROVIDER vazio conta como none; local/api → NotImplementedError (C-07)"

patterns-established:
  - "Erros de validação nomeiam o campo na mensagem (ValueError)"
  - "Log de fallback sem conteúdo do aluno: só tempo-limite ou tipo da exceção"
  - "Prova de portão de CI em cópia descartável fora do repositório"

duration: ~25min
started: 2026-12-10
completed: 2026-12-10
---

# Phase 2 Plan 01: decide_next, feedback e portão de 90% — Summary

**Núcleo do tutor sem banco nem grafo: decisão REPEAT/ADVANCE pura e testada por grade exaustiva, retorno por template com fallback do redator, e CI exigindo 90% de ramos no `librai_tutor`.**

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Tabela de decisão completa | Pass | 4 testes nomeados por linha, bordas (limiar exato, `nextafter` abaixo, acerto na última, tentativa > máx, label None, máx = 1), grade exaustiva × 4 valores de máximo contra oráculo, pureza (50 chamadas) |
| AC-2: Entradas inválidas recusadas | Pass | 12 casos em `decide_next` (inclui NaN, bool, string) + `RecognitionResult` (confiança e `inference_ms`) + `Decision` incoerente |
| AC-3: Feedback por template | Pass | Textos exatos dos 4 motivos + `wrong_sign` sem rótulo (None e ""); nenhum "errado"; `local`/`api`/desconhecido com erro explícito |
| AC-4: Fallback do redator e 280 | Pass | Ok → `llm` com strip e truncamento; lento (0,05 s), exceção, vazio, `None` e não-texto → template; espião confere os 6 campos exatos |
| AC-5: Portão de 90% | Pass | `ci.sh` e step "Cobertura de ramos do tutor >= 90%" no `ci.yml`; cópia sem `test_feedback.py`: total 84,66% passa, tutor 74% falha (exit 2) |

## Accomplishments

- `decide_next` como função pura, com a tabela no docstring e a ordem de avaliação da spec
- `generate_feedback` com redator injetável, tempo-limite por parâmetro e fallback sem propagar exceção
- Tutor com 100% de cobertura de ramos; suíte completa 167 testes em ~8 s

## Verification

- `uv run pytest -q` → 167 passed; `ruff check` e `ruff format --check` limpos
- `CI_SKIP_WEB=1 bash scripts/ci.sh` → exit 0 (web não tocado por este plano)
- `grep -ri errado modulos/tutor/src` vazio; `git diff --stat -- especificacoes app/api` vazio durante o APPLY
- /code-review: nenhum achado

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 1 | Duas linhas > 100 colunas (ruff E501) reescritas |
| Scope additions | 0 | — |
| Deferred | 0 | — |

Validações extras, dentro do espírito do plano: `Feedback` recusa texto vazio, > 280 ou fonte desconhecida; `decide_next` recusa `expected_label` vazio e `recognition` de outro tipo.

## Spec Accommodation (UNIFY)

- `especificacoes/ACOMODACOES.md` §3 ganhou a linha "02-01 (`wrong_sign` sem rótulo)". O texto de `ferramentas-agente.md` §4 muda quando a G-08 (PENDENCIAS-FASES-3-5.md) autorizar.

## Next Phase Readiness

**Ready:**
- Tipos e funções reexportados em `librai_tutor` para 02-02 (`NovaTentativa`) e 02-03 (nós `decidir` e `redigir`)

**Concerns:**
- Nenhum

**Blockers:**
- None

---
*Phase: 02-tutor, Plan: 01*
*Completed: 2026-12-10*
