---
description: "LibrAI — current position and accumulated context"
type: ProjectState
about: "LibrAI"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-03)

**Core value:** Estudante de Libras pratica sozinho e sabe na hora se executou o sinal certo, com um agente que decide repetir ou avançar sem nunca dizer "errado" a quem acertou.
**Current focus:** v0.1 · Fase 2 Tutor — primeira fatia (decide_next + grafo, terminal)

## Current Position

Milestone: v0.1 Initial Release
Phase: 2 of 7 (Tutor — primeira fatia) — Planning
Plan: 02-01 aprovado; 02-02 e 02-03 criados (APPLY depois do plano da Fase 4 e do markdown de pendências)
Status: PLAN created, ready for APPLY
Last activity: 2026-12-10 — Planos 02-02, 02-03, 04-01..03 e PENDENCIAS-FASES-3-5.md

Progress:
- Milestone: [█░░░░░░░░░] 14% (1 de 7 fases)
- Phase 2: [░░░░░░░░░░] 0%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ○        ○     [Plan created, awaiting approval]
```

## Accumulated Context

### Decisions
- PAUL inicializado na raiz do repositório (projeto inteiro); `modulos/*/.paul/` continuam vazios
- PROJECT.md preenchido a partir das specs (arquitetura, telas, coletas), sem walkthrough
- Layout híbrido: pacote `librai_<m>` por módulo em `modulos/<m>/src`, API de composição em `app/api`, web em `app/web`, um SQLite
- Deploy: imagens no ghcr.io/ddea-ufpb, só com CI verde (job `ci-ok`)
- Fase 1 dividida em 3 planos (01-01 CI, 01-02 schema, 01-03 deploy)
- DDL único em app/api (`librai_api/db/schema.sql`), cópia literal de modelo-dados.md; posse por módulo via repositórios depois
- Banco: `conectar` exige WAL; `aplicar_schema` versiona por user_version sob BEGIN IMMEDIATE
- Pytest com filterwarnings=error; só a depreciação httpx do starlette é ignorada
- ADR-0001..0008 valem como decisões fechadas; ADR-0008 é exceção explícita à AC-2 do FI-01
- 10/12: ordem de trabalho definida pelo usuário: planejar a Fase 2 inteira (02-01..03) → planejar a Fase 4 → markdown de pendências das Fases 3 e 5 → só então APPLY (02-01 já aprovado)
- 10/12: SQL do repositório do tutor fica na API (F2-03 literal, confirmado); demo vira `python -m librai_api.demo_tutor` (ajuste de C-04, registrar no ACOMODACOES no UNIFY do 02-03)
- 10/12: Fase 4 em 3 planos (04-01 domínio, 04-02 vídeo, 04-03 HTTP com premissas das Fases 3/5); planejada à frente, executa depois da 5 (G-02)
- 10/12: PENDENCIAS-FASES-3-5.md com G-08..10, P3-01..08, P5-01..07 para os alunos
- 10/12: LangGraph 1.3.2 (estável na data) só no pacote do tutor
- Fase 2 dividida em 3 planos: 02-01 decide_next + feedback + portão 90%; 02-02 repositório (start_session, record_attempt, skip/abandon); 02-03 grafo + FakeRecognizer + demo
- Fase 1: API aplica o schema no startup; deploy via workflow_run com head_sha; `latest` só no topo da main; portas do host configuráveis
- Respostas de PERGUNTAS.md (Diogo e Ivaldo; commit de Diogo, 01/12) viraram Key Decisions no PROJECT.md; 01-03 ganhou `permissions: {}` no workflow e permissões só no job (A-02)

### Deferred Issues
- Faltam artefatos citados: `CONTRATOS.md`, FI-01, teste de independência (marco: antes da integração da Fase 3), `scripts/verificar_rastreabilidade.py`
- Lacunas abertas: L-02, L-03, L-04, L-06, L-07, L-08 (L-01 fechada por C-03)
- npm audit: postcss vulnerável via next 15 (1 moderada, 1 alta); risco aceito (A-08), reavaliar antes da Fase 5
- CI local em /mnt/e (NTFS/WSL) leva ~5 min; em disco Linux 35 s
- Scripts versionados com +x via `git add --chmod=+x` (core.filemode=false)
- AC-5 do 01-01 validado no GitHub em 03/12: o 1º run (47189717614) falhou em `test_dois_processos…` — bug real: `PRAGMA journal_mode = WAL` em banco novo devolve "database is locked" sem consultar o busy_timeout. Corrigido em `conectar` (`_ativar_wal` repete até o prazo); teste agora com 8 processos; reprodução: 25 falhas em 320 processos antes, 0 depois
- Fase 1: deploy real validado em 03/12 (run 47197719252): api e web publicadas com `sha-1c9c7bd…` e `latest`, topo conferido. Falta conferir na UI se os pacotes estão privados (A-03): o token local do gh não tem `read:packages`
- Fase 1: `ci.yml` em actions v4 (Node 20 descontinuado) → atualizar para as versões do deploy
- Fase 1: actionlint não rodou (docker run negado pela política); YAML coberto só por teste estático
- check_integrity.sql cobre só posição × resultados; tentativa REPEAT sem bump de version não é detectada (decidir na fase 7)
- sqlite3 CLI ausente na máquina: uso documentado do check_integrity não exercitado

- PERGUNTAS.md respondido (367000c, a79bbe3). Pendências que sobraram:
  - A-01: todos os colaboradores são admin; A-02: Actions e política de pacotes liberam a publicação
  - Correções de spec aplicadas (R-07, `ferramentas-agente.md` §2 e §4, README) e registradas em `especificacoes/ACOMODACOES.md`, que também lista o que ainda muda nas Fases 2–4
  - Proporção da câmera: estratégia aceita (coordenadas proporcionais aos pixels); mecanismo no plano da Fase 3
  - Glosas lexicais: estratégia aceita (fora do banco no MVP; decidir A07 no plano da Fase 4)
  - Espelhamento: estratégia aceita (`x → 1 − x` em todo quadro); validar com fixtures na Fase 3

- `PERGUNTAS-FASES.md` respondido (Diogo 08/12, Ivaldo 10/12): decisões no PROJECT.md e no ROADMAP.md; REQ-13 e template `low_confidence` alterados na spec (ACOMODACOES.md). Pendências:
  - F3-06 (Ivaldo → Diogo): reconhecimento contínuo com buffer de 30 quadros e envio automático com a mão parada. Responder antes do plano da Fase 3. Cuidado: envio automático conta tentativas e interage com o limite de 3 (ADR-0008)
  - G-03: quem revisa os PRs de quem
  - G-05/A-03: Diogo confere a visibilidade dos pacotes e dá acesso ao professor
  - F3-05: termos de consentimento das fixtures não informados; F4-01: quem aparece nos vídeos e termo ainda não assinado
  - F4-05: licença dos dados do VLibras não confirmada (não bloqueia o MVP)
  - Limitação registrada: sem pessoa fluente em Libras para revisar textos, vídeos e curadoria (F2-04, F4-01, F4-03)

### Blockers/Concerns
- None (vocabulário alinhado por B-04: só as 20 letras do RF na prática)

## Session Continuity

Last session: 2026-12-10
Stopped at: Fases 2 e 4 planejadas; PENDENCIAS-FASES-3-5.md escrito
Next action: /paul:apply .paul/phases/02-tutor/02-01-PLAN.md (alunos respondem PENDENCIAS-FASES-3-5.md em paralelo)
Resume file: .paul/phases/02-tutor/02-01-PLAN.md

---
*STATE.md — Updated after every significant action*
