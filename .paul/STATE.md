---
description: "LibrAI — current position and accumulated context"
type: ProjectState
about: "LibrAI"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-03)

**Core value:** Estudante de Libras pratica sozinho e sabe na hora se executou o sinal certo, com um agente que decide repetir ou avançar sem nunca dizer "errado" a quem acertou.
**Current focus:** v0.1 · Fase 1 Fundação · próximo: plano 01-03 (Docker Compose + GHCR)

## Current Position

Milestone: v0.1 Initial Release
Phase: 1 of 7 (Fundação) — In progress
Plan: 01-03 created, awaiting approval
Status: PLAN created, ready for APPLY
Last activity: 2026-12-03 — Respostas de PERGUNTAS.md incorporadas (PROJECT, ROADMAP, 01-03-PLAN)

Progress:
- Milestone: [█░░░░░░░░░] 10%
- Phase 1: [██████░░░░] 67%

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
- Respostas de PERGUNTAS.md (Diogo e Ivaldo; commit de Diogo, 01/12) viraram Key Decisions no PROJECT.md; 01-03 ganhou `permissions: {}` no workflow e permissões só no job (A-02)

### Deferred Issues
- Faltam artefatos citados: `CONTRATOS.md`, FI-01, teste de independência (marco: antes da integração da Fase 3), `scripts/verificar_rastreabilidade.py`
- Lacunas abertas: L-02, L-03, L-04, L-06, L-07, L-08 (L-01 fechada por C-03)
- npm audit: postcss vulnerável via next 15 (1 moderada, 1 alta); risco aceito (A-08), reavaliar antes da Fase 5
- CI local em /mnt/e (NTFS/WSL) leva ~5 min; em disco Linux 35 s
- `scripts/ci.sh`: gravar +x no primeiro commit (`git add --chmod=+x`); core.filemode=false
- AC-5 do 01-01 ainda não validado no GitHub (sem push)
- check_integrity.sql cobre só posição × resultados; tentativa REPEAT sem bump de version não é detectada (decidir na fase 7)
- sqlite3 CLI ausente na máquina: uso documentado do check_integrity não exercitado

- PERGUNTAS.md respondido (367000c, a79bbe3). Pendências que sobraram:
  - Admin/owner ainda não identificado (A-01); Actions + política de pacotes da org só se confirmam no 1º push (A-02)
  - Correções de spec a cargo de Diogo (não editamos `especificacoes/`): R-07 e `ferramentas-agente.md` §2 (mão direita, `cv2.flip`, 42 valores x/y); README (B-02 dica, D-01 "enfileira")
  - Proporção da câmera: estratégia aceita (coordenadas proporcionais aos pixels); mecanismo no plano da Fase 3
  - Glosas lexicais: estratégia aceita (fora do banco no MVP; decidir A07 no plano da Fase 4)
  - Espelhamento: estratégia aceita (`x → 1 − x` em todo quadro); validar com fixtures na Fase 3

### Blockers/Concerns
- None (vocabulário alinhado por B-04: só as 20 letras do RF na prática)

## Session Continuity

Last session: 2026-12-03
Stopped at: Respostas incorporadas; plan 01-03 ajustado, aguardando aprovação
Next action: Review and approve plan, then run /paul:apply .paul/phases/01-fundacao/01-03-PLAN.md
Resume file: .paul/phases/01-fundacao/01-03-PLAN.md

---
*STATE.md — Updated after every significant action*
