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
| 2 | Tutor — primeira fatia (decide_next + grafo, terminal) | 3/3 | ✅ Complete | 2026-12-10 |
| 3 | Captura — submit_attempt, idempotência, pool | TBD | Not started | - |
| 4 | Catálogo — curadoria e curriculum_order | 0/3 | Planned (04-03 depende das Fases 3 e 5) | - |
| 5 | Contas, consentimento e app do aluno | TBD | Not started | - |
| 6 | Progresso e painel do professor (pós-MVP) | TBD | Not started | - |
| 7 | Envelope medido (QS-01..QS-04, baseline) | TBD | Not started | - |

**Ordem de execução (G-02, 08/12/2026):** 2 → 3 → 5 → 4 (só C01/C02) → 7 → 6 (pós-MVP: só se sobrar tempo, F6-01). Os números das fases ficam como estão para não quebrar referências. Não há datas fixadas pela disciplina (G-01): o ritmo é definido pelo planejamento.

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
- Sinais de teste = letras das 20 classes reais (B-04), `curriculum_order` alfabético (F2-01)
- Seleção da sessão: primeiro os sinais ainda não dominados (REQ-13 revisto, F2-02)
- `tutor` declara o repositório como interface; a API implementa sobre SQLite (F2-03)
- `low_confidence` com "a mão" (F2-04); portão de cobertura de 90% só para `librai_tutor` (F2-05)

**Plans:**
- [x] 02-01: decide_next + generate_feedback (templates, fallback) + portão de 90%
- [x] 02-02: repositório (interface no tutor, SQLite na API): start_session (REQ-13 revisto), record_attempt, skip/abandon
- [x] 02-03: grafo LangGraph de 5 nós + FakeRecognizer + demo no terminal

### Phase 3: Captura

**Goal:** `submit_attempt` com validação do payload, pool de reconhecimento (2×N, 503) e o RF real atrás de `recognize_sign`; limiar medido.
**Depends on:** Phase 2 (`record_attempt`, `FakeTutor` ↔ `FakeRecognizer`); `CONTRATOS.md` (B-03)
**Research:** Likely (equivalência do vetor web × original)

**Scope (respostas de 01/12/2026):**
- Copiar `librai_rf.joblib` com licença MIT; `scikit-learn==1.7.2`; teste carrega o modelo e prediz amostra do dataset original (C-01)
- Vetor de 42 valores x/y (pulso, escala pulso→ponto 9) (C-02); uma mão por quadro, duas → nova captura (D-03)
- Espelhar `x → 1 − x` em **todo** quadro (emula o `cv2.flip` do original) e provar com as fixtures (corrigir `ferramentas-agente.md` §2 e R-07)
- Normalizar em coordenadas proporcionais aos pixels: `frame_width`/`frame_height` no payload (F3-01); duas mãos → 422 `multiple_hands` (F3-02)
- Modelo em `modulos/captura/modelos/` com licença; 1 processo uvicorn + pool de `RECOGNIZER_WORKERS` (F3-04); 40 linhas do `dataset.csv` como fixture (F3-03)
- Fixtures das letras A–E com página de coleta mínima feita nesta fase (F3-05)
- **Aberto:** reconhecimento contínuo com buffer de 30 quadros e envio automático com a mão parada (F3-06, proposta de Ivaldo aguardando Diogo)
- Fixtures: Diogo e Ivaldo, letras A–E × 20 tentativas (5 por mão de cada um), só mão e letra, termos fora do Git (D-04)
- Medição do limiar por limiar e por mão → ADR (D-07)
- Modelo MediaPipe por hash SHA-256 e WASM servidos de `app/web/public/` (D-05) — pode cair na Fase 5 (web)

### Phase 4: Catálogo (mínimo C01/C02)

**Plans:**
- [ ] 04-01: sinal — criação/edição com versão otimista, transições, requisitos de publicação, rótulos (regras e duplo no catalogo, SQLite na API)
- [ ] 04-02: vídeo de referência — tipo por conteúdo, limite em blocos, gravação atômica em /data/media
- [ ] 04-03: rotas HTTP de curadoria + get_sign + leitura do vídeo (premissas P-1..P-8 a revalidar depois das Fases 3 e 5)

**Scope (respostas de 10/12/2026):** vídeos curtos de referência gravados pela equipe com termo assinado, REQ-44 inalterado (F4-01); descrições de Diogo, `regional_variant = "Nacional"`, `source_credit = "Equipe LibrAI (DINF00071/UFPB)"` (F4-02); Diogo e Ivaldo admin com revisão cruzada (F4-03); corpus VLibras e gabarito fora do sistema (F4-04); vídeos em `/data/media`, servidos pela API (F4-06); envelope: versão otimista + p95 de `get_sign`/`list_signs` (G-06)

### Phase 5: Contas, consentimento e app do aluno

**Scope (respostas de 08/12/2026):** proxy HTTPS com certificado local no Compose para a demo no celular (F5-01); cookie assinado com `LIBRAI_SECRET_KEY` do ambiente (F5-02); termo escrito pela equipe (F5-03); `create_admin` interativo (F5-04); visual próprio, Android intermediário + Chrome, acessibilidade automática (F5-05); Next 16 avaliado no início (F5-06); exclusão de conta fora do MVP (F5-07)

### Phase 6: Progresso e professor (pós-MVP)

**Scope:** só se sobrar tempo após a Fase 7 (F6-01); envelope: matrícula idempotente + p95 de `list_class_difficulties` (G-06)

### Phase 7: Envelope medido

**Scope (respostas de 08/12/2026):** scripts em `scripts/medicoes/` rodados sob demanda na máquina de referência (D-06), resultados em `medicoes/AAAA-MM-DD/`; CI só com versões curtas (F7-01); segunda consulta no `check_integrity.sql` (F7-02)

---
*Roadmap created: 2026-11-30*
*Last updated: 2026-12-10*
