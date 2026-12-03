# LibrAI

Prática guiada de Libras: um agente conduz a sessão e usa reconhecimento de sinais como ferramenta
para decidir o que vem depois.

> **Status:** Fase 1 (Fundação) concluída em 03/12/2026: workspace por módulo, CI que falha quando
> deve, schema SQLite com as restrições no banco e imagens publicadas no GHCR só com CI verde.
> Próxima: Fase 2 (tutor no terminal). Roteiro em [`.paul/ROADMAP.md`](.paul/ROADMAP.md).
>
> **Disciplina:** DINF00071 — Desenvolvimento Dirigido por Especificação com Agentes · CI/UFPB · 2026.2

---

## O problema

Quem começa a aprender Libras trava no mesmo ponto: consegue estudar o vocabulário sozinho, mas não
tem como saber se o sinal que está fazendo está certo. Vídeo e aplicativo mostram o sinal correto e
não olham de volta. Sem devolutiva, o estudante repete o erro até ele virar hábito — e a correção,
quando aparece, chega tarde e cara.

Quem tem acesso a um intérprete ou a um professor resolve isso. A maioria não tem.

## O que o sistema faz

Apresenta uma tarefa de sinalização, captura a tentativa pela câmera, usa um modelo de
reconhecimento para avaliar o que foi feito, e **decide o próximo passo** a partir do resultado:
repetir ou avançar. Ao pedir para repetir, o retorno explica o motivo e pode trazer uma dica
(ver [ACOMODACOES.md](especificacoes/ACOMODACOES.md), B-02). O agente conduz a sessão; o
modelo é ferramenta dentro dela, não o produto.

## Quem usa

| Papel | O que precisa |
|---|---|
| Estudante de Libras | Praticar sozinho e saber, na hora, se acertou — sem depender de alguém disponível |
| Professor ou intérprete | Ver onde a turma trava e acompanhar progresso sem corrigir vídeo a vídeo |

## Fora de escopo (preliminar — o grupo fecha e justifica)

- Tradução automática de Libras para português: problema de pesquisa, não cabe no prazo.
- Treinar um modelo novo de reconhecimento: o sistema **usa** um modelo, não o produz.
- Sinais de contexto e expressão facial gramatical: o MVP fica no vocabulário isolado.
- Certificação ou avaliação formal de proficiência.

## Módulos

Um repositório, quatro módulos independentes. Cada módulo tem persistência, API, componente
concorrente, desempenho medido e testes — os cinco, sozinho.

| # | Módulo | Responsável | O que faz |
|---|---|---|---|
| 1 | `captura` | Diogo | Recebe a tentativa do estudante, valida o payload, aguarda vaga no pool de reconhecimento (espera limitada a 2×N, 503 acima disso; sem fila persistente) e chama o reconhecedor |
| 2 | `tutor` | Diogo | Agente que lê o resultado e decide repetir ou avançar (a dica vai no retorno de uma repetição); mantém o estado da sessão e é o único dono da gravação da tentativa (`record_attempt`) |
| 3 | `catalogo` | Ivaldo | Vocabulário, trilhas e histórico de tentativas; API de consulta |
| 4 | `progresso` | Ivaldo | Progresso do estudante, painel do professor e relatórios |

**Contrato principal:** o resultado da tentativa — identificador do sinal esperado, o que o modelo
reconheceu e a confiança. O tutor decide a partir disso e nunca a partir do vídeo.

**Limiar de confiança é decisão de produto, não detalhe técnico:** abaixo de quanto o sistema diz
"não consegui ver" em vez de dizer "errado"? Dizer "errado" para quem acertou é o pior erro
possível aqui.

## Dados e privacidade

O sistema captura **imagem de pessoa**, o que é dado pessoal sensível — potencialmente biométrico.
Decisões da arquitetura (ADR-0002, REQ-11):

- A imagem nunca sai do navegador: o MediaPipe extrai os pontos das mãos (`landmarks`) no próprio
  aparelho, e só esses números vão para a API.
- Nem imagem nem `landmarks` do aluno são persistidos: o que fica no banco é o resultado da
  tentativa. A tabela `attempt` não tem coluna onde guardar isso, e um teste garante.
- A câmera só é pedida depois de consentimento específico, versionado e revogável.
- O painel do professor mostra agregados da turma, só com 3 alunos ou mais.

**Dados:** gerados pelos usuários. O modelo de reconhecimento entra como dependência externa — e é
o maior risco técnico do projeto.

## Estrutura do repositório

```
librai/
├── README.md                  # este arquivo — brief do projeto
├── PERGUNTAS.md               # perguntas da equipe e respostas (decisões de 01/12/2026)
├── especificacoes/
│   ├── ACOMODACOES.md         # como as specs foram combinadas e cada mudança no texto
│   ├── diogo-carvalho/        # arquitetura (C4, ADRs, requisitos, contratos) e telas
│   └── ivaldo-freire/         # corpus do catálogo (VLibras + Wikcionário)
├── modulos/                   # um pacote Python por módulo: src/librai_<m>, tests/
│   ├── captura/
│   ├── tutor/                 # + corpus do Glossário IFB (Trabalho 2)
│   ├── catalogo/
│   └── progresso/
├── app/
│   ├── api/                   # FastAPI de composição + SQLite (db/schema.sql) + Dockerfile
│   └── web/                   # Next.js 15 (saída standalone) + Dockerfile
├── scripts/                   # ci.sh, smoke_compose.sh, check_integrity.sql
├── compose.yaml               # web + api + volume librai-data
├── .github/workflows/         # ci.yml (portão ci-ok) e deploy.yml (GHCR)
└── .paul/                     # planejamento: projeto, roteiro, estado, planos e sumários
```

## Como rodar

**Requisitos:** [uv](https://docs.astral.sh/uv/) (Python 3.12 é instalado por ele), Node 22 e
Docker com Compose.

```bash
uv sync                          # ambiente Python do workspace
(cd app/web && npm ci)           # dependências do web

bash scripts/ci.sh               # o mesmo portão do CI: ruff, pytest (cobertura >= 80%),
                                 # openapi.yaml, lint/tipos/build do web
CI_SKIP_WEB=1 bash scripts/ci.sh # só a parte Python
```

API e web em modo de desenvolvimento:

```bash
LIBRAI_DB_PATH=./librai.db uv run uvicorn librai_api.main:app --reload   # http://localhost:8000/healthz
(cd app/web && npm run dev)                                               # http://localhost:3000
```

O SQLite roda em WAL e exige um sistema de arquivos com memória compartilhada: no WSL, deixe o
banco no disco Linux (não em `/mnt/c` ou `/mnt/e`). A API cria o schema ao subir e não sobe se o
banco não puder ser aberto.

### Com Docker

```bash
docker compose up -d --build     # api em :8000, web em :3000, banco no volume librai-data
docker compose down              # mantém o volume; `down -v` apaga os dados
```

Portas ocupadas? `LIBRAI_API_PORT=18000 LIBRAI_WEB_PORT=13000 docker compose up -d`.

`bash scripts/smoke_compose.sh` sobe tudo num projeto isolado (`librai-smoke`, portas 18000 e
13000), confere saúde, banco e tabelas, e apaga contêineres, volume e imagens no fim.

### Imagens publicadas

A cada push na `main` com CI verde, o workflow `Deploy` publica o commit que passou no CI:

- `ghcr.io/ddea-ufpb/librai-api` e `ghcr.io/ddea-ufpb/librai-web`
- tag `sha-<commit>` (imutável; use para identificar a versão demonstrada) e `latest` (só se o
  commit ainda for o topo da `main`)

As imagens são privadas. Para baixar, faça login com um token que tenha `read:packages`:

```bash
echo "$TOKEN" | docker login ghcr.io -u <usuario> --password-stdin
LIBRAI_TAG=sha-<commit> docker compose pull && LIBRAI_TAG=sha-<commit> docker compose up -d
```

## Artefatos de entrada

- [ ] **FI-01 de cada integrante**, com as seções 7 e 8 escritas no nível do módulo
- [ ] **CONTRATOS.md** do grupo: os quatro módulos, os contratos entre pares que se tocam e o duplo de cada contrato
- [ ] **Teste de independência** respondido por cada integrante
- [x] **Telas do sistema** (Trabalho 1): 18 fichas em `especificacoes/diogo-carvalho/telas/`
- [x] **Artefatos de arquitetura** (Trabalho 1): arc42 enxuto em `especificacoes/diogo-carvalho/arquitetura/`

Os três pendentes têm marco combinado: antes da integração da Fase 3 (PERGUNTAS.md, B-03).

## Como o trabalho é conduzido

O trabalho segue o ciclo **Plan → Apply → Unify** do PAUL, com o estado em [`.paul/`](.paul/): o
plano declara critérios de aceitação verificáveis, a execução segue o plano aprovado (com revisão
de código obrigatória antes do fechamento) e o fechamento compara planejado com entregue num
`SUMMARY.md`. O PAUL foi iniciado na raiz, para o projeto inteiro; as fases seguem por módulo.

A **Fase 1 (Fundação)** é a mesma para todos os projetos da turma: scaffold com CI que falha quando
deve, banco com as restrições de dados no schema, e deploy que só publica com o CI verde. A
diferença entre os projetos começa na Fase 2.

## Licença

MIT.
