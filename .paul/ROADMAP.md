---
description: "LibrAI — milestone and phase structure"
type: Roadmap
about: "LibrAI"
---

# Roadmap: LibrAI

## Overview

Prática guiada de Libras com agente tutor: o navegador extrai landmarks, o reconhecedor classifica e uma regra determinística decide repetir ou avançar. O sistema também tem curadoria do catálogo e painel do professor. O trabalho começa pela Fundação comum da turma (CI, schema, deploy). Depois segue por módulo: a primeira fatia é o tutor no terminal com `FakeRecognizer`, seguida de captura, catálogo, app do aluno e professor. Fecha com a medição do envelope.

## Current Milestone

**v0.1 Initial Release** (v0.1.0)
Status: In progress
Phases: 1 of 7 complete

## Phases

| Phase | Name | Plans | Status | Completed |
|-------|------|-------|--------|-----------|
| 1 | Fundação (scaffold, CI, schema, deploy) | 3/3 | ✅ Complete | 2026-12-03 |
| 2 | Tutor — primeira fatia (decide_next + grafo, terminal) | TBD | Not started | - |
| 3 | Captura — submit_attempt, idempotência, pool | TBD | Not started | - |
| 4 | Catálogo — curadoria e curriculum_order | TBD | Not started | - |
| 5 | Contas, consentimento e app do aluno | TBD | Not started | - |
| 6 | Progresso e painel do professor (pós-MVP) | TBD | Not started | - |
| 7 | Envelope medido (QS-01..QS-04, baseline) | TBD | Not started | - |

Fases 2 a 7 são provisórias; o detalhe vem quando cada uma for planejada.

## Phase Details

### Phase 1: Fundação

**Goal:** Repositório com layout híbrido por módulo, CI que falha quando deve, schema SQLite com as restrições do DDL e deploy de imagens no GHCR só com CI verde.
**Depends on:** Nothing (first phase)
**Research:** Unlikely (stack fixada no PROJECT.md)

**Scope:**
- Workspace `uv` com um pacote Python por módulo em `modulos/<m>/` + API FastAPI de composição em `app/api` + Next.js em `app/web`
- GitHub Actions: lint, tipos, testes com cobertura, validação do `openapi.yaml`, build do web
- DDL de `contratos/modelo-dados.md` aplicado e testado (invariantes no banco)
- Docker Compose (`web`, `api`, volume `librai-data`) e publicação no `ghcr.io` condicionada ao CI

**Plans:**
- [x] 01-01: Scaffold do workspace + CI que falha quando deve
- [x] 01-02: Schema SQLite com todas as restrições + testes de invariantes
- [x] 01-03: Docker Compose + publicação no GHCR só com CI verde

### Phase 2: Tutor — primeira fatia

**Goal:** `decide_next` e o grafo LangGraph de 5 nós rodando no terminal com `FakeRecognizer` e LLM desligado (QS-05).
**Depends on:** Phase 1 (workspace, schema)
**Research:** Likely (API do LangGraph estável; L-01 já fechada)

**Scope (respostas de 01/12/2026):**
- Grafo `validar → reconhecer → decidir → redigir → gravar`, `StateGraph` sem checkpointer, estado por requisição (C-03)
- `decide_next` só `REPEAT`/`ADVANCE`; dica é texto do feedback (B-02); máx. 3 tentativas (ADR-0008)
- Feedback por template com `LIBRAI_LLM_PROVIDER=none`; `wrong_sign` reescrito (C-05, C-07)
- `record_attempt` (sessão + tentativa + resultado, `BEGIN IMMEDIATE`) pertence ao tutor (D-02)
- Demo `python -m librai_tutor.demo` com roteiro: acerto, baixa confiança, letra diferente, limite (C-04)
- Sinais de teste = letras das 20 classes reais (B-04)

### Phase 3: Captura

**Goal:** `submit_attempt` com validação do payload, pool de reconhecimento (2×N, 503) e o RF real atrás de `recognize_sign`; limiar medido.
**Depends on:** Phase 2 (`record_attempt`, `FakeTutor` ↔ `FakeRecognizer`); `CONTRATOS.md` (B-03)
**Research:** Likely (equivalência do vetor web × original)

**Scope (respostas de 01/12/2026):**
- Copiar `librai_rf.joblib` com licença MIT; `scikit-learn==1.7.2`; teste carrega o modelo e prediz amostra do dataset original (C-01)
- Vetor de 42 valores x/y (pulso, escala pulso→ponto 9) (C-02); uma mão por quadro, duas → nova captura (D-03)
- Espelhar `x → 1 − x` em **todo** quadro (emula o `cv2.flip` do original) e provar com as fixtures (corrigir `ferramentas-agente.md` §2 e R-07)
- Normalizar em coordenadas proporcionais aos pixels (dimensões no payload ou proporção fixa na captura — escolher no plano)
- Fixtures: Diogo e Ivaldo, 5 letras × 20 tentativas (5 por mão de cada um), só mão e letra, termos fora do Git (D-04)
- Medição do limiar por limiar e por mão → ADR (D-07)
- Modelo MediaPipe por hash SHA-256 e WASM servidos de `app/web/public/` (D-05) — pode cair na Fase 5 (web)

---
*Roadmap created: 2026-11-30*
*Last updated: 2026-12-03*
