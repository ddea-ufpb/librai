# Pendências para planejar as Fases 3 e 5

As Fases 2 (tutor) e 4 (catálogo) já estão planejadas em `.paul/phases/`. Antes de planejar a
Fase 3 (captura) e a Fase 5 (contas, consentimento e app do aluno), faltam as respostas abaixo.
Elas vieram de três fontes:

- o que ficou em aberto no `PERGUNTAS-FASES.md`;
- dúvidas que surgiram ao escrever os planos das Fases 2 e 4;
- lacunas da spec.

**Como responder:** igual ao `PERGUNTAS-FASES.md`. Escreva a resposta no campo **Resposta**, com
nome e data, e faça commit na `main`. "Ok, padrão" vale como resposta. Quando a pergunta for de uma
pessoa específica, ela vem indicada em **Para**.

Ordem de execução combinada (G-02): 2 → 3 → 5 → 4. A Fase 4 foi planejada antes, mas o plano 04-03
(rotas HTTP) depende das Fases 3 e 5 e tem premissas a revalidar (P-1 a P-8 no próprio plano).

---

## Para conhecimento (já decidido, nada a responder)

- **F2-03 confirmado ao pé da letra (10/12/2026).** O `librai_tutor` tem a interface do repositório,
  as regras e um duplo em memória. O SQL fica em `librai_api/repositorios/`. O mesmo teste de
  contrato roda contra o duplo e contra o SQLite. O `catalogo` segue o mesmo padrão.
- **C-04 ajustado.** A demo do tutor passa a ser `python -m librai_api.demo_tutor`, porque precisa
  do schema e do SQL, que moram na API. A mudança será registrada em `especificacoes/ACOMODACOES.md`.
- **Revisão cruzada (F4-03) só como processo.** A spec não tem código de erro para "quem publica é
  quem criou", então o plano 04-01 não impõe isso no código. Se quiserem que imponha, ver a P5-05.
- **Argon2id** é obrigatório pelo REQ-06, então a Fase 5 adiciona a dependência `argon2-cffi`.

---

## G. Geral

### G-08 · Autorização para ajustar a spec
- **Para:** Diogo
- **Contexto:** as Fases 3 a 5 mudam a spec em pontos já decididos:
  - `frame_width`/`frame_height` (F3-01);
  - 422 `multiple_hands` e o novo REQ-62 (F3-02);
  - uma mão por quadro no `AttemptRequest` (D-03);
  - rota do vídeo (P5-03);
  - nome da demo (C-04).
- **Pergunta:** o agente pode aplicar esses ajustes em `especificacoes/` registrando cada um em
  `ACOMODACOES.md`, como foi feito com o R-07? Ou você prefere editar a spec?
- **Padrão:** o agente aplica e registra; você revisa no diff.
- **Resposta:**

### G-09 · Revisão de PRs e proteção da `main` (G-03, G-04)
- **Contexto:** a execução é mista (G-03), mas ainda não está definido quem revisa os PRs de quem.
  A proteção da `main` pode ser ativada por qualquer admin (G-04) e ainda não foi.
- **Perguntas:**
  1. Cada um revisa os PRs dos módulos do outro (Diogo revisa `catalogo`/`progresso`, Ivaldo
     revisa `tutor`/`captura`)?
  2. A proteção da `main` (PR + `ci-ok` obrigatórios, sem revisão obrigatória) é ativada agora,
     antes do APPLY da Fase 2?
- **Padrão:** (1) sim, revisão cruzada; (2) ativar depois que este arquivo for respondido.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: revisão cruzada, e a proteção da `main` é ativada depois que este arquivo for respondido.

### G-10 · Visibilidade das imagens (G-05, A-03)
- **Para:** Diogo
- **Pergunta:** os pacotes `librai-api` e `librai-web` estão privados? O professor recebeu acesso de
  leitura?
- **Resposta:**

---

## F3. Captura

### P3-01 · Reconhecimento contínuo (F3-06)
- **Para:** Diogo (proposta de Ivaldo, ver F3-06 no `PERGUNTAS-FASES.md`)
- **Contexto:** a proposta envia os últimos 30 quadros automaticamente quando a mão para. O ADR-0008
  limita a 3 tentativas por sinal, e cada envio conta como uma tentativa. Se o envio for automático,
  um aluno que ainda está ajustando a mão pode gastar as 3 tentativas sem querer.
- **Perguntas:**
  1. De acordo com o fluxo de Ivaldo na Fase 3?
  2. O que evita gastar tentativas sem querer? Opções:
     - (a) depois de cada retorno, o próximo envio automático só acontece quando a mão sai do quadro
       e volta;
     - (b) contagem regressiva visível (ex.: 1 s parado) antes do envio, cancelável;
     - (c) envio automático, mas o botão "Gravar" continua como alternativa (acessibilidade).
  3. Mostrar a letra ao vivo antes de contar como tentativa? Se sim: rota só de reconhecimento, sem
     gravar (carga no pool), ou modelo no navegador (o RF é Python; exigiria exportar)?
  4. Limiar de "mão parada": medir com as fixtures da F3-05?
- **Padrão:**
  1. Sim.
  2. (a) + (b) + (c): a mão sai e volta, contagem regressiva de 1 s, e o botão continua.
  3. Sem letra ao vivo no MVP: só o indicador "mão detectada / parada".
  4. Sim: limiar medido com as fixtures e registrado no mesmo ADR do D-07.
- **Resposta:** (Ivaldo, 10/12/2026) (1) Sim. (2) Ok, padrão: (a), (b) e (c). (3) Quero a letra reconhecida aparecendo ao vivo,
  antes de contar como tentativa, porque o projeto é reconhecimento em tempo real. Entre a rota só de
  reconhecimento e o modelo no navegador, a escolha técnica fica com o Diogo. (4) Ok, padrão.

### P3-02 · Termos das fixtures e data da coleta (F3-05)
- **Contexto:** a coleta (A–E, 20 tentativas por letra, as duas mãos de cada um) depende de termo
  assinado, guardado fora do Git. Isso ainda não foi informado.
- **Perguntas:**
  1. Os termos já foram assinados?
  2. As fixtures (só landmarks, sem imagem) podem ficar no repositório, em
     `modulos/captura/tests/fixtures/`, citando o id do termo?
  3. Quando é a coleta?
- **Padrão:** termo assinado antes da coleta; fixtures no repositório; coleta logo depois da página
  de coleta (primeiro plano da Fase 3).
- **Resposta:** (Ivaldo, 10/12/2026) (1) Sim, os termos já foram assinados. (2) Sim, as fixtures ficam no repositório.
  (3) A data não está marcada; a coleta acontece logo depois da página de coleta.

### P3-03 · `CONTRATOS.md`, FI-01 e teste de independência (B-03)
- **Contexto:** o README pede `CONTRATOS.md` (FI-02, com os duplos), uma FI-01 por integrante e um
  teste de independência antes da integração da Fase 3. Os planos da Fase 2 já definem:
  - o contrato `Reconhecedor` / `RecognitionResult`, em `librai_tutor.contratos`;
  - os duplos `FakeRecognizer`, `RoteiroRecognizer` e `RepositorioSessaoEmMemoria`.
- **Perguntas:**
  1. O agente gera um rascunho do `CONTRATOS.md` a partir do código da Fase 2, e vocês revisam?
  2. A FI-01 é escrita por cada um (é entrega individual da disciplina)?
  3. "Teste de independência" = o módulo passa nos próprios testes sem importar outro módulo além
     dos contratos (verificado por um teste de imports no CI)?
- **Padrão:** (1) sim, no fim da Fase 2; (2) cada um escreve a sua; (3) sim.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: rascunho do `CONTRATOS.md` no fim da Fase 2, cada um escreve a sua FI-01, e o
  teste de independência é o teste de imports no CI.

### P3-04 · MediaPipe no navegador: Fase 3 ou 5? (D-05)
- **Contexto:** a página de coleta (F3-05) roda o MediaPipe no navegador, então ela precisa do
  modelo (com hash SHA-256) e do WASM servidos de `app/web/public/`.
- **Pergunta:** o D-05 entra na Fase 3, junto da página de coleta?
- **Padrão:** sim. A Fase 5 só reaproveita.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: entra na Fase 3.

### P3-05 · Autenticação antes da Fase 5
- **Contexto:** `submit_attempt` exige aluno autenticado com consentimento (REQ-01, REQ-08), mas
  contas e consentimento são da Fase 5, que vem depois da 3.
- **Pergunta:** como a Fase 3 entrega o endpoint?
  - (a) O endpoint usa uma dependência `aluno_atual` que, até a Fase 5, sempre responde 401. Os
    testes a substituem (`dependency_overrides`). A Fase 5 só troca a implementação.
  - (b) Trazer o núcleo de autenticação (login, cookie, consentimento) para a Fase 3.
- **Padrão:** (a). Nenhuma rota fica aberta sem autenticação, e a Fase 3 não cresce.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: opção (a).

### P3-06 · Convenções HTTP compartilhadas
- **Contexto:** a Fase 3 cria as primeiras rotas de negócio, e as próximas (Fase 5 e 04-03)
  seguem o padrão que ela fixar.
- **Perguntas:**
  1. Os modelos Pydantic são escritos à mão e um teste compara o `app.openapi()` com o
     `openapi.yaml`? Ou gerados do `openapi.yaml` (ex.: `datamodel-code-generator`, dependência
     nova)?
  2. Todos os erros seguem o schema `Error` do OpenAPI por um handler único que traduz o `codigo` de
     cada erro de domínio?
  3. Uma conexão SQLite por requisição (dependência que abre e fecha)?
- **Padrão:** (1) escritos à mão, com teste de conformidade; (2) sim; (3) sim.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão nas três.

### P3-07 · Pool e máquina da demonstração (F3-04, QS-04)
- **Perguntas:**
  1. Em qual máquina roda a demonstração (CPU, núcleos)? A meta de p95 é medida nela.
  2. Valor padrão de `RECOGNIZER_WORKERS`?
- **Padrão:** (1) notebook de quem conduz a demo, informado na Fase 3; (2) `2`, ajustável por
  variável de ambiente.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: notebook de quem conduzir a demo, ainda a definir; `RECOGNIZER_WORKERS=2`.
  Com a letra ao vivo (P3-01), a carga do pool precisa ser medida nessa máquina.

### P3-08 · Medição do limiar (D-07)
- **Pergunta:** quem roda a medição com as fixtures e escreve o ADR do limiar e da "mão parada"?
- **Padrão:** o agente roda e redige; Diogo revisa e aprova.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: o agente roda e redige; Diogo revisa e aprova.

---

## F5. Contas, consentimento e app do aluno

### P5-01 · Texto do termo de câmera (F5-03)
- **Contexto:** a tela de consentimento (A02) precisa do texto da versão 1 antes do plano da UI.
- **Perguntas:** quem escreve? Até quando? Onde fica: `especificacoes/` ou `app/web`?
- **Padrão:** Diogo escreve com base no ADR-0002, antes do plano de UI da Fase 5; o texto fica em
  `especificacoes/termos/camera_processing-v1.md` e a versão é copiada para o app.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão.

### P5-02 · Limite de tentativas de login (REQ-03)
- **Contexto:** 5 falhas em 15 minutos bloqueiam o e-mail. O DDL não tem tabela para isso.
- **Pergunta:** o controle fica em memória (zera quando a API reinicia; basta, porque roda um único
  processo uvicorn, F3-04) ou numa tabela nova?
- **Padrão:** em memória, com o reinício documentado como limitação.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: em memória.

### P5-03 · Rota que serve o vídeo de referência (F4-06)
- **Contexto:** o OpenAPI devolve `reference_media.url`, mas não declara nenhuma rota que sirva o
  arquivo. O plano 04-03 depende disso (premissa P-4).
- **Pergunta:** adicionar `GET /api/v1/media/{media_id}` ao `openapi.yaml`, com estas regras?
  - exige sessão;
  - o aluno só lê vídeos de sinais publicados;
  - suporta `Range`, para o vídeo permitir avançar e voltar.
- **Padrão:** sim, registrado no `ACOMODACOES.md`.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: adicionar a rota com as três regras.

### P5-04 · Telas da curadoria (C01/C02)
- **Contexto:** o MVP inclui C01/C02 (G-02), mas o plano da Fase 4 cobre só o domínio e a API.
- **Pergunta:** as telas entram:
  - (a) num plano 04-04, depois da base web da Fase 5;
  - (b) na própria Fase 5;
  - (c) não entram, e a curadoria usa a API (Swagger/`curl`) na demo?
- **Padrão:** (a).
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: (a), plano 04-04.

### P5-05 · Regras da curadoria que a spec não cobre
- **Para:** Ivaldo
- **Perguntas:**
  1. A revisão cruzada (F4-03) vira regra no código ("quem publica não pode ser quem criou", com
     novo erro) ou fica só como processo?
  2. Trocar o vídeo de um sinal já publicado o devolve para `in_review`? Isso o tiraria das sessões
     em andamento: o aluno receberia 404 em `get_sign`.
  3. `duration_ms` fica `NULL` (o navegador lê a duração do próprio vídeo) ou a imagem ganha
     `ffprobe` para medir no upload?
- **Padrão:** (1) só processo; (2) não muda o status, e a troca fica registrada em
  `uploaded_by`/`uploaded_at`; (3) `NULL`.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: (1) só processo; (2) a troca não muda o status; (3) `duration_ms` fica `NULL`.

### P5-06 · Vídeos de referência: quem aparece e termo (F4-01)
- **Para:** Ivaldo
- **Pergunta:** quem grava os vídeos das letras? O termo de uso de imagem já foi assinado? Sem isso,
  nenhum sinal pode ser publicado (REQ-41: `consent_confirmed`).
- **Resposta:** (Ivaldo, 10/12/2026) Ainda não definimos quem grava, e o termo de uso de imagem não foi assinado. Precisa ser
  resolvido antes de publicar qualquer sinal.

### P5-07 · Proxy HTTPS da demonstração (F5-01)
- **Contexto:** a opção (a) foi aceita. Um jeito simples é o Caddy com `tls internal` num perfil
  `demo` do Compose: dispensa o `mkcert`, mas o certificado raiz do Caddy precisa ser instalado no
  celular. O Chrome do Android aceita certificados instalados pelo usuário.
- **Pergunta:** de acordo? Quem testa a instalação do certificado no Android antes da demo?
- **Padrão:** Caddy com `tls internal` no perfil `demo`; quem conduz a demo testa no próprio
  aparelho.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: Caddy com `tls internal` no perfil `demo`; quem conduzir a demo testa no
  próprio aparelho.

---

## Registro de respostas

| Id | Respondido por | Data | Decisão resumida | Vira |
|---|---|---|---|---|
| G-09 | Ivaldo | 10/12/2026 | Padrão: revisão cruzada; proteger a `main` depois | `.paul/PROJECT.md` |
| P3-01 | Ivaldo | 10/12/2026 | De acordo, com a letra ao vivo antes da tentativa; mecanismo a definir por Diogo | Plano da Fase 3 |
| P3-02 | Ivaldo | 10/12/2026 | Termos assinados; fixtures no repositório; coleta sem data | Plano da Fase 3 |
| P3-03 | Ivaldo | 10/12/2026 | Padrão | Plano da Fase 3 |
| P3-04 | Ivaldo | 10/12/2026 | Padrão: MediaPipe na Fase 3 | Plano da Fase 3 |
| P3-05 | Ivaldo | 10/12/2026 | Padrão: `aluno_atual` responde 401 até a Fase 5 | Plano da Fase 3 |
| P3-06 | Ivaldo | 10/12/2026 | Padrão | Plano da Fase 3 |
| P3-07 | Ivaldo | 10/12/2026 | Padrão; máquina a definir | Plano da Fase 3 |
| P3-08 | Ivaldo | 10/12/2026 | Padrão | Fase 3 |
| P5-01 | Ivaldo | 10/12/2026 | Padrão: Diogo escreve o termo | Plano da Fase 5 |
| P5-02 | Ivaldo | 10/12/2026 | Padrão: limite de login em memória | Plano da Fase 5 |
| P5-03 | Ivaldo | 10/12/2026 | Padrão: `GET /api/v1/media/{media_id}` | `openapi.yaml`; `ACOMODACOES.md` |
| P5-04 | Ivaldo | 10/12/2026 | Padrão: telas no plano 04-04 | Plano 04-04 |
| P5-05 | Ivaldo | 10/12/2026 | Padrão nas três | Plano da Fase 4 |
| P5-06 | Ivaldo | 10/12/2026 | Quem grava a definir; termo não assinado | Pendência |
| P5-07 | Ivaldo | 10/12/2026 | Padrão: Caddy no perfil `demo` | Plano da Fase 5 |
