---
phase: 02-tutor
plan: 03
subsystem: tutor + api
tags: [langgraph, grafo, fake-recognizer, demo, idempotencia, req-11]

requires:
  - phase: 02-tutor/02-01
    provides: decide_next, generate_feedback, contratos
  - phase: 02-tutor/02-02
    provides: RepositorioSessao (duplo e SQLite), resultados Gravada/Duplicada/SinalMudou/VersaoMudou
provides:
  - librai_tutor.grafo (construir_grafo, GRAFO, processar_tentativa, EntradaTentativa, ResultadoTentativa)
  - librai_tutor.contratos.Reconhecedor e Landmarks
  - librai_tutor.erros.SemMaoDetectada e ReconhecedorIndisponivel(retry_after)
  - librai_tutor.duplos.FakeRecognizer, RoteiroRecognizer, RecognizerQueFalha
  - RepositorioSessao.tentativa_por_client_id (contrato do 02-02 ampliado)
  - python -m librai_api.demo_tutor
affects: [fase 3 (captura implementa Reconhecedor; submit_attempt chama processar_tentativa e traduz erros), fase 7 (log JSON por tentativa para QS-04)]

tech-stack:
  added: [langgraph 1.3.2 (só no librai-tutor), langchain-core 1.9.4 (transitiva)]
  patterns: [nós async (conexão sqlite3 presa à thread do loop), dependências e landmarks em config.configurable, laço de regravação por aresta condicional]

key-files:
  created: [modulos/tutor/src/librai_tutor/grafo.py, modulos/tutor/tests/test_grafo.py, app/api/src/librai_api/demo_tutor.py, app/api/tests/test_demo_tutor.py]
  modified: [modulos/tutor/pyproject.toml, uv.lock, librai_tutor/contratos.py, erros.py, duplos.py, repositorio.py, app/api/src/librai_api/repositorios/sessao_sqlite.py, app/api/tests/repositorios/test_contrato_repositorio.py, especificacoes/ACOMODACOES.md (UNIFY), .paul/PROJECT.md (UNIFY)]

key-decisions:
  - "Todos os nós async: o LangGraph roda nós síncronos em thread do executor, e sqlite3 recusa outra thread"
  - "Landmarks fora do estado do grafo (_Bolsa em configurable, entregue uma vez) para não vazar em callbacks/tracing"
  - "Até 3 regravações depois da primeira (4 gravações); na 4ª VersaoMudou → 503 Retry-After 1"
  - "validar busca a duplicata antes de ler o estado"

patterns-established:
  - "Duplo que confere a thread dona (pega regressão de nó síncrono)"
  - "Espião de callbacks do LangChain para provar que dado sensível não passa"
  - "Demo determinística testada por saída completa e por subprocess"

duration: ~1h15
started: 2026-12-10
completed: 2026-12-10
---

# Phase 2 Plan 03: grafo LangGraph e demo no terminal — Summary

**Primeira fatia do tutor fechada: um `StateGraph` de 5 nós liga reconhecedor, decisão, retorno e gravação atômica; a demo roda uma sessão A–E num SQLite e termina `finished` com saída idêntica em toda execução.**

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Estrutura do grafo | Pass | Nós e arestas conferidos por `get_graph()`; sem checkpointer; invocações independentes |
| AC-2: Uma tentativa ponta a ponta | Pass | Reconhecedor chamado 1×; parâmetros da sessão em `decide_next`; campos gravados; `total_ms ≥ inference_ms`; log JSON exato; landmarks fora de estado, callbacks e log |
| AC-3: Idempotência e erros antes de gravar | Pass | Duplicata sem reconhecer; inativa e stale sem reconhecer; erros do reconhecedor propagam a mesma instância sem gravar |
| AC-4: Conflito de versão (§5) | Pass | Redecide sem reconhecer; limite vira max_attempts_reached; 3 regravações gravam na 4ª; 4 conflitos → 503; concorrente que avança → stale; Duplicada na gravação → existente |
| AC-5: Demo no terminal | Pass | Roteiro completo; saída igual em duas execuções e via subprocess; banco temporário apagado; `--banco` mantém (4 mastered, 1 not_mastered, 8 attempts, integridade vazia); caminho existente recusado |
| AC-6: Dependência isolada | Pass | `langgraph` só em `modulos/tutor/pyproject.toml`, fixado no lock; sem avisos novos; tutor 100% |

## Verification

- `CI_SKIP_WEB=1 bash scripts/ci.sh` → exit 0; 282 testes; total 99,47%; tutor 100%
- `uv run python -m librai_api.demo_tutor` → roteiro e exit 0
- Regressões provadas: nó síncrono → duplo de thread acusa; ordem antiga do `validar` → teste da corrida falha

## /code-review (3 achados, todos corrigidos com teste)

| Achado | Correção |
|---|---|
| Só 2 regravações (spec: "até 3 vezes") | `conflitos > MAX_REGRAVACOES`; testes de 3 conflitos (grava na 4ª) e 4 conflitos (503) |
| `validar` lia estado antes da duplicata: reenvio concorrente devolvia estado velho | Duplicata antes do estado; teste com gravação concorrente entre as leituras |
| Landmarks no estado de entrada iam para callbacks/tracing do LangChain (REQ-11) | `_Bolsa` em `configurable` (repr omitido, entrega única); espião de callbacks prova que nada passa |

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Bug real achado pela demo | 1 | Nós async (sqlite3 em thread do executor) |
| Contrato do 02-02 ampliado | 1 | `tentativa_por_client_id` (Protocol, duplo, SQLite + teste de contrato) para a idempotência antes de reconhecer |
| Arquivo não tocado | 1 | `librai_tutor/__init__.py`: grafo importado de `librai_tutor.grafo` |
| Não verificado | 1 | `smoke_compose.sh` não rodou; a imagem da API agora inclui langgraph (build validado no deploy) |

## Spec Accommodation (UNIFY)

- `ACOMODACOES.md` §3: linha "C-04 (demo)". `.paul/PROJECT.md`: comando da demo corrigido.

## Next Phase Readiness

**Ready:**
- Fase 3 implementa `Reconhecedor` na `captura` (levantando `SemMaoDetectada`/`ReconhecedorIndisponivel`) e chama `processar_tentativa` no `submit_attempt`
- Rascunho do `CONTRATOS.md` a partir de `contratos.py`, `repositorio.py` e `duplos.py` (P3-03)

**Concerns:**
- Chamadas ao repositório SQLite rodam no loop (bloqueio curto); medir no QS-04 (Fase 7)

**Blockers:**
- None

---
*Phase: 02-tutor, Plan: 03*
*Completed: 2026-12-10*
