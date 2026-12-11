---
description: "Estudante de Libras pratica sozinho e sabe na hora se executou o sinal certo, com um agente que decide repetir ou avançar sem nunca dizer errado a quem acertou."
type: Project
about: "LibrAI"
---

# LibrAI

## What This Is

Prática guiada de Libras: um agente tutor apresenta o sinal, recebe os pontos das mãos (`landmarks`) extraídos no próprio navegador, usa um modelo de reconhecimento como ferramenta e decide repetir ou avançar. O sistema tem também painel do professor (agregados da turma) e console de curadoria (catálogo licenciado e revisado). O modelo é uma ferramenta dentro da sessão, não o produto.

Disciplina DINF00071 — Desenvolvimento Dirigido por Especificação com Agentes · CI/UFPB · 2026.2. Um repositório com quatro módulos independentes (`captura`, `tutor`, `catalogo`, `progresso`). Cada módulo entrega sozinho os cinco itens do envelope: persistência, API com contrato, componente concorrente, desempenho medido e testes.

## Core Value

Estudante de Libras pratica sozinho e sabe na hora se executou o sinal certo, com um agente que decide repetir ou avançar sem nunca dizer "errado" a quem acertou.

## Current State

| Attribute | Value |
|-----------|-------|
| Type | Application |
| Version | 0.0.0 |
| Status | Fase 1 (Fundação) completa — próximo: Fase 2 (Tutor) |
| Last Updated | 2026-12-03 |

## Fontes da especificação (leitura obrigatória antes de planejar)

| Artefato | Caminho | Conteúdo |
|---|---|---|
| Brief | `README.md` | problema, módulos, privacidade, fora de escopo |
| Arquitetura (arc42 enxuto) | `especificacoes/diogo-carvalho/arquitetura/` | metas, C4 L1/L2, 8 ADRs (MADR), 61 requisitos EARS, qualidade QS-01..05, riscos/lacunas, glossário |
| Contratos | `.../arquitetura/contratos/` | `openapi.yaml` (34 operações, `x-screens`/`x-requirements`), `ferramentas-agente.md`, `modelo-dados.md` (DDL SQLite, 11 tabelas) |
| Telas | `especificacoes/diogo-carvalho/telas/` | 18 fichas (G01–G02, A01–A08, P01–P04, C01–C04), diretrizes globais, inventário |
| Corpus do catálogo | `especificacoes/ivaldo-freire/coleta/` | 161 glosas VLibras + Wikcionário; gabarito de 40 itens (`nivel_dificuldade`, `pre_requisitos`) → `curriculum_order` |
| Corpus do tutor | `modulos/tutor/` | 96 verbetes do Glossário IFB (CM/M); gabarito de 40 itens (`configuracao_mao`, `movimento`) |

## Requirements

### Core Features

- **Sessão guiada (tutor):** sessão de `SESSION_SIZE` = 5 sinais por `curriculum_order`; o agente (LangGraph, 5 nós: validar → reconhecer → decidir → redigir → gravar) decide `REPEAT`/`ADVANCE` por regra determinística `decide_next` (REQ-13–REQ-30, REQ-53, REQ-58)
- **Captura e reconhecimento:** MediaPipe Hands no navegador → só `landmarks` numéricos (≤ 90 quadros, ≤ 512 KB) → `recognize_sign` em pool de processos com fila limitada (REQ-09–REQ-11, REQ-16, REQ-27, REQ-28)
- **Retorno ao aluno:** resultado + motivo da decisão + `feedback_text` (LLM opcional, fallback para template em 3 s); pular sinal; resumo da sessão (REQ-17–REQ-23, REQ-31)
- **Catálogo e curadoria:** ciclo `draft → in_review → published → archived`, vídeo de referência com licença e consentimento, `regional_variant` e `source_credit` sempre visíveis, reportes (REQ-33–REQ-35, REQ-41–REQ-48)
- **Progresso e professor:** turmas com código de convite, agregados com mínimo de 3 alunos, sem ranking (REQ-32, REQ-36–REQ-40)
- **Contas e consentimento:** papéis `student`/`teacher`/`admin`, Argon2id, consentimento da câmera versionado e revogável (REQ-01–REQ-08, REQ-12, REQ-56, REQ-59)

### Módulos

| # | Módulo | Responsabilidade | Requisitos principais |
|---|---|---|---|
| 1 | `captura` | Recebe a tentativa (`submit_attempt`), valida o payload, controla o pool (espera limitada 2×N, 503; sem fila persistente) e expõe `recognize_sign` — D-01/D-02 | REQ-09–REQ-11, REQ-25–REQ-28, REQ-30, REQ-49, REQ-50 |
| 2 | `tutor` | Agente que decide `REPEAT`/`ADVANCE` (dica = conteúdo do feedback de REPEAT, B-02), gera feedback e é **único dono** da transação `record_attempt` — D-02 | REQ-13–REQ-24, REQ-29, REQ-53, REQ-58 |
| 3 | `catalogo` | Vocabulário, trilhas (`curriculum_order`), curadoria, API de consulta | REQ-33–REQ-35, REQ-41–REQ-48 |
| 4 | `progresso` | Progresso do aluno, painel do professor, relatórios | REQ-31, REQ-32, REQ-36–REQ-40 |

**Responsáveis (B-01, decidido por Diogo e Ivaldo):** Diogo → `tutor` e `captura`; Ivaldo → `catalogo` e `progresso`; contas e consentimento na API compartilhada, contrato documentado em conjunto.

**Contrato principal entre módulos:** o resultado da tentativa — sinal esperado, rótulo reconhecido e confiança. O tutor decide a partir disso e nunca a partir do vídeo.

### Validated (Shipped)
- ✓ Workspace uv com um pacote por módulo + API de composição + web, CI que falha quando deve (`ci-ok`) — Fase 1
- ✓ Schema SQLite igual ao DDL da spec, em WAL, com as invariantes do ADR-0003 e do REQ-11 recusadas pelo banco — Fase 1
- ✓ Docker Compose (`web`, `api`, `librai-data`) e publicação no GHCR só com CI verde — Fase 1

### Active (In Progress)
None yet.

### Planned (Next)
- Fase 2 (Tutor): `decide_next` + grafo de 5 nós no terminal com `FakeRecognizer`
- Fases 3 a 7 conforme ROADMAP.md

### Out of Scope
- Tradução Libras ↔ português e reconhecimento de Libras contínua — problema de pesquisa
- Treinar modelo novo de reconhecimento — o sistema **usa** o Random Forest do LibrAI original
- Avaliação separada de parâmetros (configuração de mão, ponto de articulação, movimento, expressão facial) e sinais de contexto
- Múltiplos agentes; LLM como decisor
- Trilhas personalizadas por histórico de longo prazo; dashboard institucional
- Certificação ou avaliação formal de proficiência
- Integração com SIGAA/Moodle, login social, e-mail, recuperação de senha
- Persistir imagem, vídeo ou `landmarks` do aluno

## Target Users

**Primary:** aluno de Libras (ouvinte ou surdo, iniciante a intermediário)
- pratica sozinho, 5 a 15 min, no celular (retrato) ou no desktop
- quer saber na hora se executou o sinal certo

**Secondary:**
- professor/intérprete — vê onde a turma trava, sem corrigir vídeo a vídeo (P01–P04, pós-MVP)
- administrador/curador fluente em Libras — mantém o catálogo licenciado (C01–C04)
- partes afetadas não usuárias: comunidade surda (variante regional nunca tratada como única), pessoas filmadas nas referências, produtores de material

## Constraints

### Technical Constraints
- Backend e agente: Python 3.12, FastAPI, Pydantic v2 (schemas gerados do OpenAPI), LangGraph com **um único** agente
- Persistência: SQLite 3 em WAL, `busy_timeout=5000`, escrita em `BEGIN IMMEDIATE`, acesso por camada de repositório
- Web: Next.js 15 / React / TypeScript, um único app com rotas por papel; `@mediapipe/tasks-vision` servido localmente (sem CDN)
- Reconhecimento: Random Forest (`models/librai_rf.joblib`, github.com/diogo19025/LibrAI, MIT — copiar com licença e aviso de copyright; 10,8 MiB, sem LFS) salvo com `scikit-learn==1.7.2`; 20 classes estáticas `A B C D E F G I L M N O P Q R S T U V W`; 4.065 amostras de **uma pessoa, mão direita**, palma para a câmera, com `cv2.flip(frame, 1)` antes da detecção (C-01)
- Vetor do modelo (C-02): 21 pontos na ordem do MediaPipe, só `x,y`; subtrai o pulso (ponto 0) e divide pela distância 2D pulso→ponto 9 (mín. `1e-6`); 42 valores `x0, y0, …, x20, y20`. **Corrige** a spec (`ferramentas-agente.md` §2 e R-07 dizem mão esquerda e espelhar só a direita)
- Sem filas nem brokers (sem Redis/Celery); sem GPU, inferência em CPU
- Docker Compose: serviços `web` e `api` (API + pool de reconhecimento), volume `librai-data`
- LLM opcional: `LIBRAI_LLM_PROVIDER = none | local | api`, timeout 3 s, nunca recebe dado pessoal
- Testes: pytest (+ Schemathesis, Locust); Playwright opcional

### Business Constraints
- Disciplina de 60 h, equipe pequena; MVP fechável no semestre
- Domínio baixo-médio em LangGraph → grafo pequeno de propósito
- Conta Claude Pro agora; modelo local a partir da Semana 8
- Cada módulo cumpre sozinho os cinco itens do envelope
- Ciclo por plano: Plan → Audit → Apply → Unify

### Compliance Constraints
- LGPD: imagem do aluno é dado sensível (art. 5º II, art. 11) → quadros nunca saem do navegador; `attempt` não tem coluna para imagem nem pontos
- Consentimento específico e revogável (art. 8º) antes de pedir a câmera; revogação encerra a sessão ativa
- Minimização: professor vê só agregados; taxas por turma só com ≥ 3 alunos
- Referências publicadas exigem `license` + `consent_confirmed`; corpora sob CC BY-SA 4.0 (Wikcionário) e CC BY-NC-SA (IFB, Signbank)
- WCAG 2.2 AA; pt-BR; nenhuma informação só sonora

## Key Decisions

| Decision | Rationale | Date | Status |
|----------|-----------|------|--------|
| ADR-0001: regra determinística decide `REPEAT`/`ADVANCE`; LLM só redige o feedback | 100% testável sem LLM; funciona com `LIBRAI_LLM_PROVIDER=none` | 2026-10-27 | Active |
| ADR-0002: landmarks extraídos no navegador; nenhuma imagem trafega | "0 imagens persistidas" vira propriedade da arquitetura | 2026-10-27 | Active |
| ADR-0003: idempotência por `client_attempt_id` + versão otimista + restrições únicas | Concorrência sem infraestrutura extra; invariantes no banco | 2026-10-27 | Active |
| ADR-0004: inferência em `ProcessPoolExecutor` com fila 2×N e 503 | Latência limitada, degradação explícita | 2026-10-27 | Active |
| ADR-0005: SQLite em WAL com `BEGIN IMMEDIATE` | Zero operação; migrar a PostgreSQL se p95 de lock > 100 ms | 2026-10-27 | Active |
| ADR-0006: LangGraph sem checkpointer, dentro da API; verdade no banco | Um único estado durável | 2026-10-27 | Active |
| ADR-0007: um app web com rotas por papel | Um build, um cliente gerado do OpenAPI | 2026-10-27 | Active |
| ADR-0008: máx. 3 tentativas por sinal → `ADVANCE` com `not_mastered` | Garante o término; **exceção explícita à AC-2 do FI-01 — não "corrigir" de volta** | 2026-10-27 | Active |
| Init PAUL na raiz (projeto inteiro), não por módulo | Escolha do usuário no init | 2026-11-30 | Active |
| Layout híbrido: pacote por módulo em `modulos/<m>/` + API FastAPI e SQLite únicos em `app/api` | Respeita a independência do README e o C4/ADR-0005 | 2026-11-30 | Active |
| Deploy = imagens no GHCR publicadas só com CI verde | Sem servidor para manter na Fase 1 | 2026-11-30 | Active |
| Deploy por `workflow_run` do CI com checkout do `head_sha`; `latest` só avança no topo da `main` | Publica exatamente o que passou; re-run de commit antigo não regride `latest` | 2026-12-03 | Active |
| API aplica o schema no startup (lifespan) e não sobe sem banco; sem conexão global | Nunca "saudável" sem banco | 2026-12-03 | Active |
| Imagens GHCR privadas; `sha-<commit>` + `latest`; sem servidor, demo local com Compose; sem limpeza automática (A-03/04/06/09) | Respostas de Diogo e Ivaldo | 2026-12-01 | Active |
| PR + `ci-ok` obrigatórios na `main`, sem revisão; ativar após a 1ª execução do CI (A-05) | Proposta aceita; ação do admin | 2026-12-01 | Active (todos são admin) |
| Next 15 mantido; avisos do `npm audit` revistos antes da Fase 5 (A-08) | Stack fixada | 2026-12-01 | Active |
| "Dica" é conteúdo do feedback em `REPEAT`; enum, DDL e `decide_next` inalterados; README a ajustar (B-02) | Coerência com ADR-0001 | 2026-12-01 | Active |
| Prática e `curriculum_order` só com as 20 letras do modelo; glosas lexicais não geram tentativa nem ganham rótulo fictício (B-04) | Modelo atual só reconhece letras estáticas | 2026-12-01 | Active |
| Grafo de 5 nós `validar → reconhecer → decidir → redigir → gravar`, `StateGraph` sem checkpointer; LangGraph estável fixado no `uv.lock` (C-03, fecha L-01) | ADR-0006 | 2026-12-01 | Active |
| Demo `python -m librai_api.demo_tutor` (o SQL mora na API, F2-03): 5 sinais, SQLite temporário, roteiro fixo do `FakeRecognizer` com acerto, baixa confiança, letra diferente e limite de tentativas (C-04) | Primeira fatia do FI-01 | 2026-12-01 | Active |
| `wrong_sign` = "O sistema reconheceu {recognized_gloss} nesta tentativa. Quer rever o exemplo e tentar de novo?"; demais templates mantidos (C-05) | Atribui ao reconhecedor; respeita variante regional | 2026-12-01 | Active |
| Enriquecedor do corpus IFB é offline (Trabalho 2), fora do fluxo de tentativa e de `decide_next` (C-06) | Independência das Fases 2/3 | 2026-12-01 | Active |
| Fase 2 com `LIBRAI_LLM_PROVIDER=none`; sem API paga; Ollama `qwen3:1.7b` é experimento da Semana 8 (C-07) | Sem chave nem faturamento | 2026-12-01 | Active |
| Fronteira captura/tutor: captura = endpoint, payload, pool, `recognize_sign`; tutor = `decide_next`, feedback, `record_attempt`; duplos `FakeRecognizer`/`FakeTutor` (D-02) | Um dono por transação | 2026-12-01 | Active |
| Payload: landmarks normalizados de imagem (x,y,z) do MediaPipe; uma mão por quadro; duas mãos → pedir nova captura (D-03) | Igual ao original | 2026-12-01 | Active |
| `hand_landmarker.task` fixado por SHA-256 `fbc2a300…7cde1`; `@mediapipe/tasks-vision` fixado no lockfile após teste; copiados para `app/web/public/` no build (D-05) | ADR-0002, sem CDN | 2026-12-01 | Active |
| Baseline QS-04 no computador de Diogo, Compose limitado a 4 CPUs, sem GPU, `RECOGNIZER_WORKERS=3`, ambiente registrado (D-06) | Fecha a máquina de referência de L-04 | 2026-12-01 | Active |
| Espelhamento: `x → 1 − x` em **todo** quadro antes da normalização, emulando o `cv2.flip` do original (não "só se Right"); validar com as fixtures da Fase 3 | Treino com quadro espelhado e mão direita | 2026-12-03 | Active |
| Proporção da câmera: a normalização tem de usar coordenadas proporcionais aos pixels (o payload passa a trazer largura/altura do quadro, ou a captura fixa a proporção); mecanismo escolhido no plano da Fase 3 | Escala pulso→ponto 9 muda entre paisagem (treino) e retrato (celular) | 2026-12-03 | Active |
| Glosas lexicais fora do banco no MVP; estudo delas em A07 decidido no plano da Fase 4 sem rótulo fictício nem mudança silenciosa do DDL | B-04 × `sign.recognizer_label`/`curriculum_order` NOT NULL | 2026-12-03 | Active |
| Ordem de execução 2 → 3 → 5 → 4 (C01/C02) → 7 → 6 (pós-MVP); sem datas fixadas (G-01, G-02, F6-01) | Respostas de 08 e 10/12 | 2026-12-10 | Active |
| Execução mista das fases (G-03); qualquer admin ativa a proteção da `main` (G-04); só a equipe e o professor usam o sistema (G-07) | Respostas de 08/12 | 2026-12-10 | Active |
| Envelope de `catalogo`: versão otimista + p95 de `get_sign`/`list_signs`; de `progresso`: matrícula idempotente + p95 de `list_class_difficulties` (G-06) | Cada módulo cumpre sozinho os cinco itens | 2026-12-10 | Active |
| Fase 2: letras em ordem alfabética; sessão começa pelos sinais não dominados (REQ-13 revisto); repositório como interface no `tutor`; cobertura de 90% só no `librai_tutor` (F2-01..05) | Respostas de 08/12 | 2026-12-10 | Active |
| Fase 3: `frame_width`/`frame_height` no payload; 422 `multiple_hands`; 40 linhas do `dataset.csv` como fixture; modelo em `modulos/captura/modelos/`; 1 uvicorn + pool; fixtures A–E com página de coleta (F3-01..05) | Respostas de 08/12 | 2026-12-10 | Active |
| Fase 4: vídeos da equipe com termo; descrições do Diogo; variante "Nacional"; admin com revisão cruzada; corpus VLibras fora do sistema; mídia em `/data/media` (F4-01..06) | Respostas de 10/12 | 2026-12-10 | Active |
| Fase 5: HTTPS local no Compose; `LIBRAI_SECRET_KEY`; termo da equipe; `create_admin` interativo; Next 16 avaliado no início; exclusão fora do MVP (F5-01..07) | Respostas de 08/12 | 2026-12-10 | Active |
| Fase 7: medições sob demanda em `scripts/medicoes/`, resultados em `medicoes/`; segunda consulta no `check_integrity.sql` (F7-01, F7-02) | Respostas de 08/12 | 2026-12-10 | Active |
| Limiar 0,80 provisório; Fase 3 mede acerto e taxa de `low_confidence` por limiar e por mão; valor final em ADR (D-07) | L-02 | 2026-12-01 | Active |

## Lacunas abertas (não inventar — decidir no momento indicado)

| ID | Lacuna | Valor provisório | Quando |
|---|---|---|---|
| ~~L-01~~ | Estrutura exata do grafo | **fechada (C-03):** 5 nós | — |
| L-02 | `CONFIDENCE_THRESHOLD` | 0,80 | Fase 3: curva acerto × limiar, por mão → ADR (D-07) |
| L-03 | Conjunto de 5 a 10 sinais | subconjunto das 20 letras do RF (B-04); fixtures cobrem 5 letras (D-04) | antes da integração do modelo |
| L-04 | Metas de desempenho | p95 ≤ 2 s, p99 ≤ 4 s (10 sessões) | após o baseline de QS-04 (máquina definida em D-06) |
| L-06 | Provedor de LLM | `none` (C-07) | experimento Ollama na Semana 8 |
| L-07 | Exclusão de conta | cascata; `consent` guardado por 5 anos | consolidação do grupo |
| L-08 | Referência das letras em imagem ou vídeo | vídeo mp4/webm | consolidação do grupo |
| — | Tamanho do corpus do tutor (96 < 150 pedidos) | 96; professor avaliou o trabalho sem objeção, sem dispensa formal (C-06) | não bloqueia |
| ~~—~~ | Glosas lexicais como estudo (A07) | **fechada (F4-04):** fora do sistema no MVP | — |

**Artefatos de entrada citados no README e ainda ausentes:** `CONTRATOS.md` (FI-02, com os duplos), FI-01 de cada integrante (§7–8) e teste de independência — marco: antes da integração da Fase 3, sem data (B-03); `scripts/verificar_rastreabilidade.py` — procurar no working tree original ou corrigir a doc. (`scripts/check_integrity.sql` já existe, 01-02.)

## Success Metrics

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| QS-01 Persistência: sessões inconsistentes após `kill -9` | 0 em 100 interrupções; 0 imagens de aluno | - | Not started |
| QS-02 Contrato: violações no Schemathesis | 0; 34/34 operações; 0 respostas 5xx | - | Not started |
| QS-03 Concorrência: tentativas duplicadas e avanços duplos | 0 em 500 execuções; 1 sessão ativa | - | Not started |
| QS-04 Desempenho: `total_ms` de `submit_attempt` | p95 ≤ 2.000 ms, p99 ≤ 4.000 ms, 503 ≤ 1% † | - | Not started |
| QS-05 Testes: tabela de decisão e ACs | 100%; branch ≥ 90% em `tutor/`, ≥ 80% no backend; suíte < 60 s | - | Not started |
| Decisão "errado" para quem acertou | minimizada via `low_confidence` ≠ `wrong_sign` | - | Not started |

## Tech Stack / Tools

| Layer | Technology | Notes |
|-------|------------|-------|
| Frontend | Next.js 15, React, TypeScript | celular primeiro; cliente gerado do OpenAPI |
| Visão no cliente | MediaPipe Hands (`@mediapipe/tasks-vision`) | servido localmente |
| API | FastAPI, Uvicorn, Pydantic v2 | `/api/v1`, cookie `librai_session` |
| Agente | LangGraph | `StateGraph` por requisição, `TutorState` efêmero |
| Reconhecimento | scikit-learn 1.7.2 Random Forest | `ProcessPoolExecutor`, `RECOGNIZER_WORKERS` |
| Banco | SQLite 3 (WAL) | DDL em `contratos/modelo-dados.md` |
| Auth | Argon2id | lockout de 5 falhas / 15 min |
| LLM | configurável (none/local/api) | só redige o feedback; `none` até a Semana 8 |
| Testes | pytest, pytest-cov, Schemathesis, Locust, Playwright (opcional) | `FakeRecognizer`, LLM desligado |
| Deploy | Docker Compose + GHCR | um host, sem GPU; imagens `librai-{api,web}:sha-<commit>` |

## Specialized Flows

See: .paul/SPECIAL-FLOWS.md

Quick Reference:
- /impeccable → UI das telas
- /security-review → auth, consentimento, captura, upload
- /code-review → todo plano com código
- /claude-api → `generate_feedback` com provedor API

## Links

| Resource | URL |
|----------|-----|
| Repository | github.com/ddea-ufpb/librai |
| LibrAI original (modelo) | github.com/diogo19025/LibrAI |

---
*Created: 2026-11-30*
*Last updated: 2026-12-03 after Phase 1*
*PROJECT.md — Updated when requirements or context change*
