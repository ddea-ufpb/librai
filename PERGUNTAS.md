# LibrAI · Perguntas em aberto (Fase 1 → Fases 2 e 3)

> Registrado em 30/11/2026, a partir do planejamento PAUL (`.paul/`). Destinatários: **Ivaldo** e **Diogo**.
> Cada pergunta tem um id estável, quem deve responder, por que ela importa e o que fica bloqueado.
> Quando houver, aparece um **valor padrão**: se não houver resposta, o plano segue com ele e registra a decisão.
> Responda no próprio arquivo, preenchendo **Resposta:**, ou por PR. Não coloque senhas nem tokens aqui.

## Contexto rápido

A Fase 1 (Fundação) tem três planos. Os dois primeiros estão prontos no working tree de quem rodou o PAUL, ainda **sem commit**:

- **01-01:** workspace `uv` com um pacote por módulo (`modulos/<m>/src/librai_<m>`), API FastAPI em `app/api`, Next.js 15 em `app/web` e CI (`scripts/ci.sh` + `.github/workflows/ci.yml` com o job agregador `ci-ok`).
- **01-02:** schema SQLite único em `app/api`, cópia literal do DDL de `modelo-dados.md`, com 53 testes de invariantes e o `scripts/check_integrity.sql` (QS-01).

O **01-03** está planejado, mas não executado: imagens Docker `api`/`web`, `compose.yaml` com o volume `librai-data` e o workflow `deploy.yml`, que publica no GHCR (`ghcr.io/ddea-ufpb/librai-{api,web}`) **só** quando o CI passa num push para `main`, usando apenas o `GITHUB_TOKEN`.

Decisões já tomadas (não reabrir sem motivo): layout híbrido (pacote por módulo + API e SQLite únicos), deploy = imagem no GHCR, DDL único em `app/api`, e os ADR-0001 a 0008.

---

## A. Finalização do 01-03 — contas, ids, permissões e credenciais

> Nenhuma destas perguntas pede segredo. O deploy planejado usa só o `GITHUB_TOKEN` automático do Actions.
> Se alguma resposta exigir um token pessoal, **não cole aqui**: combine o cadastro como *secret* do repositório.

### A-01 · Quem administra a organização `ddea-ufpb` e o repositório `librai`?
- **Para:** Ivaldo e Diogo
- **Por quê:** os ajustes de A-02 a A-05 exigem permissão de *admin* no repositório ou de *owner* na organização.
- **Bloqueia:** primeira publicação real das imagens.
- **Resposta:**

### A-02 · O GitHub Actions está habilitado no repositório e o `GITHUB_TOKEN` pode escrever pacotes?
- **Para:** quem for admin (A-01)
- **Onde conferir:** *Settings → Actions → General*. (1) Actions permitido; (2) em *Workflow permissions*, o padrão pode ficar "Read", porque o `deploy.yml` pede `packages: write` explicitamente, mas uma política da **organização** pode bloquear isso.
- **Conferir também:** em *Organization settings → Packages*, se membros podem publicar pacotes de contêiner.
- **Bloqueia:** o `deploy.yml` falha no `docker login` ou no `push`.
- **Resposta:**

### A-03 · As imagens no GHCR serão públicas ou privadas?
- **Para:** Ivaldo e Diogo (e o professor, se ele precisar baixar)
- **Padrão:** **privadas**, visíveis a quem tem acesso ao repositório. Pacote novo no GHCR nasce privado e herda o acesso do repositório quando vinculado por `org.opencontainers.image.source`.
- **Se forem públicas:** alguém com permissão muda a visibilidade do pacote depois da primeira publicação (*Package settings → Change visibility*). Não há segredo nas imagens, mas confirmem.
- **Resposta:**

### A-04 · Os nomes e tags das imagens servem?
- **Proposta:** `ghcr.io/ddea-ufpb/librai-api` e `ghcr.io/ddea-ufpb/librai-web`, com as tags `sha-<commit>` (imutável) e `latest`.
- **Para:** Ivaldo e Diogo
- **Resposta:**

### A-05 · Proteger a `main` exigindo o check `ci-ok`?
- **Para:** admin (A-01)
- **Por quê:** o deploy já só roda com CI verde, mas sem proteção de branch dá para fazer push direto de código que quebra o CI. Com `ci-ok` obrigatório em *Branch protection / Rulesets*, merge na `main` só acontece com CI verde.
- **Padrão:** exigir `ci-ok` e PR para a `main`, sem exigir revisão (equipe pequena).
- **Atenção:** se for adotado, até commits de documentação, como este arquivo, passam a ir por PR.
- **Resposta:**

### A-06 · Há algum ambiente de execução além do registro de imagens?
- **Para:** Ivaldo e Diogo
- **Contexto:** o planejado publica as imagens e para aí: não há servidor rodando o sistema. A demonstração seria `docker compose up` numa máquina com as imagens baixadas.
- **Se existir servidor** (ex.: máquina do LAVID): host ou IP, usuário de deploy, como o acesso SSH é concedido (chave dedicada como *secret*, nunca pessoal), porta exposta, se há HTTPS/domínio e onde fica o volume `librai-data`. Isso viraria um plano novo (01-04), fora do 01-03.
- **Resposta:**

### A-07 · Quem faz o primeiro push e acompanha a primeira execução do CI e do deploy?
- **Para:** Ivaldo e Diogo
- **Por quê:** o AC-5 do 01-01 (CI no GitHub) e o AC-4 do 01-03 (deploy) só se validam de verdade no primeiro push. Até lá, são verificados localmente e por teste estático do YAML.
- **Lembrete técnico:** o repositório está com `core.filemode=false` (WSL). No primeiro commit, use `git add --chmod=+x scripts/ci.sh` (e `scripts/smoke_compose.sh`, quando existir).
- **Resposta:**

### A-08 · Aceitamos o alerta do `npm audit` no Next 15 ou migramos para o Next 16?
- **Para:** Diogo (a stack Next 15 veio da especificação)
- **Contexto:** o `postcss` que vem com o Next 15 tem 2 avisos (1 alto, 1 moderado), ambos em tempo de **build**, sobre CSS do próprio projeto. A correção oficial exige Next 16, o que muda a stack fixada em `metas-e-restricoes.md` §2.1.
- **Padrão:** manter o Next 15 e registrar como risco aceito até a fase 5 (telas).
- **Resposta:**

### A-09 · Política de retenção das imagens no GHCR
- **Para:** Ivaldo e Diogo
- **Padrão:** sem limpeza automática no semestre (volume baixo). Revisar se o espaço do plano da organização apertar.
- **Resposta:**

---

## B. Questões transversais (valem para as Fases 2 e 3)

### B-01 · Quem é responsável por cada módulo?
- **Contexto:** o README lista `captura`, `tutor`, `catalogo` e `progresso` com responsável "a definir". Pelos artefatos, Diogo trabalhou no `tutor` (corpus IFB) e Ivaldo no `catalogo` (VLibras + Wikcionário).
- **Pergunta:** confirmam isso? Quem fica com `captura` e `progresso`? Contas e consentimento não têm módulo dono: quem cuida?
- **Resposta:**

### B-02 · O README diz "repetir com dica, repetir sem dica, ou avançar", mas a arquitetura decide só `REPEAT`/`ADVANCE`
- **Para:** Diogo (ADR-0001) e Ivaldo
- **Contexto:** o ADR-0001 e o REQ-20 limitam a decisão a `REPEAT | ADVANCE`. A "dica" existe só como texto de feedback (`low_confidence` → "tente de novo com as mãos no centro…").
- **Pergunta:** "repetir com dica" é uma **terceira decisão** (muda o enum de `decision`, o DDL, o OpenAPI e a tabela de `decide_next`) ou é só o **conteúdo do feedback** num `REPEAT`?
- **Padrão:** só conteúdo do feedback; o README é ajustado para ficar coerente com o ADR-0001.
- **Bloqueia:** Fase 2 (tabela de decisão e testes do QS-05).
- **Resposta:**

### B-03 · Quando chegam os artefatos que o README cita como entrada e ainda não existem?
- `CONTRATOS.md` (FI-02: os quatro módulos, os contratos entre pares e o duplo de cada contrato)
- FI-01 de cada integrante, com as seções 7 e 8 no nível do módulo
- Teste de independência respondido por cada um
- `scripts/verificar_rastreabilidade.py`, citado em `arquitetura/README.md` §3
- **Para:** Ivaldo e Diogo
- **Bloqueia:** a fronteira exata entre `tutor` e `captura` na Fase 3 (quem grava `attempt`, quem é dono de `record_attempt`) depende do `CONTRATOS.md`.
- **Resposta:**

### B-04 · Como alinhar o vocabulário: o reconhecedor só conhece letras estáticas, mas o catálogo tem sinais lexicais
- **Para:** Ivaldo e Diogo
- **Contexto:** o Random Forest do LibrAI original classifica **letras estáticas** do alfabeto manual (R-07, L-03). O corpus do Ivaldo tem 161 glosas lexicais (ABACATE, GATO, FAMÍLIA…) que o modelo **não reconhece**. O REQ-48 exige que todo `sign.recognizer_label` esteja entre os rótulos do modelo.
- **Opções:**
  1. MVP só com letras (o catálogo do Ivaldo entra como conteúdo de estudo, em A07, sem prática).
  2. MVP com letras e, em paralelo, sinais lexicais "só estudo" (exige um campo ou status novo no `sign`, ou seja, mudança de DDL).
  3. Trocar ou estender o modelo (fora de escopo pelo FI-01: "não treinar modelo novo").
- **Padrão:** opção 1.
- **Bloqueia:** seed do catálogo, `curriculum_order` e testes de ponta a ponta.
- **Resposta:**

---

## C. Fase 2 — Tutor (primeira fatia: `decide_next` + grafo, no terminal)

### C-01 · Acesso ao modelo do LibrAI original (`github.com/diogo19025/LibrAI`)
- **Para:** Diogo
- **Perguntas:**
  1. Qual a licença do repositório e do arquivo `models/librai_rf.joblib`? Podemos **copiar o `.joblib` para este repositório** (ou baixá-lo no build por URL fixa com hash)?
  2. Qual versão do **scikit-learn** (e do Python) gerou o `.joblib`? Um joblib não carrega com segurança em versão diferente da do treino.
  3. Qual o tamanho do arquivo? (Acima de ~50 MB pede Git LFS ou download no build.)
  4. Quais são exatamente as **classes** do modelo (lista de rótulos) e com que dados ele foi treinado (quantas pessoas e amostras; mão esquerda, palma para a câmera — R-07)?
- **Bloqueia:** Fase 3 (o reconhecedor real). A Fase 2 roda com `FakeRecognizer`.
- **Resposta:**

### C-02 · Normalização dos landmarks usada no treino
- **Para:** Diogo
- **Contexto:** `ferramentas-agente.md` §2 diz "normaliza os pontos como no `collect.py`/`train.py` do LibrAI".
- **Pergunta:** qual é a normalização exata (translação pelo pulso? escala pela maior distância? usa z? ordem dos 63 valores?) e o espelhamento `x → 1 − x` para mão direita está certo para o modelo treinado com a esquerda? Se possível, mandem o trecho de código ou o commit.
- **Bloqueia:** Fase 3 (`recognize_sign`). É o tipo de detalhe que, se errado, faz o modelo "errar" quem acertou.
- **Resposta:**

### C-03 · Estrutura do grafo (L-01)
- **Para:** Diogo
- **Padrão:** 5 nós `validar → reconhecer → decidir → redigir → gravar`, `StateGraph` sem checkpointer e invocado por requisição (ADR-0006). Versão do LangGraph: a estável mais recente na data do plano, fixada no `uv.lock`.
- **Pergunta:** alguma objeção, ou preferência de versão/API do LangGraph que a equipe já conheça?
- **Resposta:**

### C-04 · O que a "primeira fatia no terminal" (FI-01 §11) precisa mostrar?
- **Para:** Diogo
- **Proposta:** um comando `python -m librai_tutor.demo` que cria uma sessão de 5 sinais num SQLite temporário, simula tentativas com `FakeRecognizer(label, confidence)` passado por argumento ou roteiro, e imprime decisão, motivo e feedback de cada uma até a sessão terminar. Sem câmera, sem LLM.
- **Pergunta:** isso atende ao que o FI-01 prometeu? Há roteiro de demonstração esperado pelo professor?
- **Resposta:**

### C-05 · Textos-modelo do feedback (template)
- **Para:** Diogo (e revisão de alguém fluente em Libras, se possível)
- **Contexto:** `ferramentas-agente.md` §4 traz os quatro textos (`correct`, `wrong_sign`, `low_confidence`, `max_attempts_reached`). As diretrizes pedem tom "tutor paciente, nunca 'errado'".
- **Pergunta:** os textos estão aprovados como estão? `wrong_sign` diz "Parece que saiu {recognized_gloss}": isso pode soar como "errado" para quem fez uma variante regional (R-03). Manter?
- **Resposta:**

### C-06 · Como o corpus do tutor (Glossário IFB, 96 verbetes, CM/M) entra no sistema?
- **Para:** Diogo
- **Contexto:** `modulos/tutor/` tem o corpus e o gabarito de 40 itens (`configuracao_mao`, `movimento`), e o `REGRAS.md` fala em "primeira execução do enriquecedor". Nenhum requisito (REQ-xx) usa esses dados, e os verbetes (ADMINISTRAÇÃO, ALÍQUOTA…) não são letras.
- **Perguntas:**
  1. O que é o "enriquecedor" (modelo local que extrai CM e M?), quando roda e onde o resultado é usado: no feedback/dica, no `description_text` do sinal, só na avaliação da disciplina?
  2. Ele faz parte das Fases 2 e 3 ou é um trabalho paralelo da disciplina?
  3. O professor já respondeu sobre o corpus ter 96 verbetes, abaixo dos 150 pedidos (`FONTE.md`)?
- **Resposta:**

### C-07 · Provedor de LLM (L-06)
- **Para:** Diogo
- **Contexto:** o padrão é `LIBRAI_LLM_PROVIDER=none` (sempre template). "Conta Claude Pro agora, modelo local na Semana 8."
- **Perguntas:**
  1. A conta Claude Pro **não** dá acesso à API. Se houver provedor `api`, de quem será a chave e o faturamento? (A chave vai como *secret*, nunca no repositório.)
  2. Qual modelo local na Semana 8 (Ollama? qual modelo?) e em que máquina roda?
  3. O LLM entra na Fase 2 ou fica para depois do reconhecedor real?
- **Padrão:** Fase 2 só com `none`; a integração com LLM vira um plano próprio, depois.
- **Resposta:**

---

## D. Fase 3 — Captura (`submit_attempt`, idempotência, pool de reconhecimento, landmarks)

### D-01 · A captura "enfileira"?
- **Para:** Ivaldo e Diogo
- **Contexto:** o README diz que o módulo `captura` "valida, **enfileira** e persiste". O FI-01 §6 e o ADR-0004 dizem **sem filas**: há só uma espera limitada do pool (2×N), com 503 acima disso.
- **Pergunta:** "enfileirar" é essa espera limitada do pool? Se for, o README é ajustado.
- **Padrão:** sim, o README é ajustado.
- **Resposta:**

### D-02 · Fronteira entre `captura` e `tutor` no fluxo de uma tentativa
- **Para:** Ivaldo e Diogo (depende do `CONTRATOS.md`, B-03)
- **Contexto:** pelo C4, o grafo do tutor faz validar → reconhecer → decidir → redigir → **gravar**, e a `captura` "persiste o registro da tentativa". Os dois não podem ser donos de `record_attempt`.
- **Proposta:** a `captura` é dona do endpoint `submit_attempt`, da validação do payload (REQ-10, REQ-28), do pool e de `recognize_sign`. O `tutor` é dono de `decide_next`, `generate_feedback` e da transação `record_attempt` (sessão + tentativa + resultado, REQ-30). O "duplo" (substituto de teste) de cada lado é o `FakeRecognizer` e um `FakeTutor`.
- **Resposta:**

### D-03 · Formato dos landmarks enviados pelo navegador
- **Para:** Diogo
- **Contexto:** o OpenAPI define `AttemptRequest.landmarks` (até 90 quadros, ≤ 512 KB, `fps` de 10 a 60, `handedness`, `points[21][3]`).
- **Perguntas:** as coordenadas são as **normalizadas** do MediaPipe (0..1 em x e y; z relativo)? Uma ou duas mãos por quadro? Se vierem duas mãos, qual o reconhecedor usa (a dominante? a de maior score?)?
- **Resposta:**

### D-04 · Fixtures de landmarks reais (QS-04 e testes do reconhecedor)
- **Para:** Ivaldo e Diogo
- **Contexto:** o QS-04 pede "landmarks reais gravados de 5 sinais (fixtures, sem imagem)", e o L-02 pede uma curva de acerto × limiar.
- **Perguntas:**
  1. Quem grava? Landmarks ainda são dado pessoal (comportamental): quem aparece precisa **consentir por escrito**, e as fixtures ficam sem nome nem metadado de pessoa. Quem assina e onde o termo fica guardado (fora do repositório)?
  2. Quantas amostras por sinal e quantas pessoas? Inclui destros, para testar o espelhamento (R-07)?
- **Padrão:** os próprios integrantes, 20 amostras por letra, as duas mãos, com termo assinado guardado fora do repositório.
- **Resposta:**

### D-05 · Arquivo do modelo MediaPipe servido localmente
- **Para:** Diogo
- **Contexto:** o ADR-0002 exige servir o `hand_landmarker.task` e o WASM do `@mediapipe/tasks-vision` pelo próprio LibrAI (sem CDN).
- **Pergunta:** qual versão do modelo e do pacote? O original usava qual? (Licença Apache-2.0; o arquivo entra em `app/web/public/` ou é baixado no build com hash conferido?)
- **Resposta:**

### D-06 · Máquina de referência para a medição de desempenho (QS-04)
- **Para:** Ivaldo e Diogo
- **Contexto:** o QS-04 prevê "Docker Compose numa máquina de 4 núcleos, sem GPU" e `RECOGNIZER_WORKERS` = núcleos − 1.
- **Pergunta:** qual máquina será a de referência para o baseline (L-04)? Notebook de algum integrante, máquina do laboratório, runner do GitHub (2 a 4 vCPUs, mas variável)?
- **Resposta:**

### D-07 · Limiar de confiança (L-02)
- **Para:** Diogo
- **Contexto:** o valor provisório é 0,80. A decisão final depende da curva medida com as fixtures (D-04).
- **Pergunta:** confirmam que a Fase 3 entrega a **medição** e propõe o valor, e que o valor final é decisão de produto registrada em ADR?
- **Resposta:**

---

## Registro de respostas

| Id | Respondido por | Data | Decisão resumida | Vira |
|---|---|---|---|---|
| | | | | |

*Ao responder, atualizem esta tabela. As decisões entram em `.paul/PROJECT.md` (Key Decisions) e nos planos das fases.*
