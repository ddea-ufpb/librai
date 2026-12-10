# Perguntas para planejar as Fases 2 a 7

Para: **Diogo e Ivaldo**. Respondam neste arquivo, no campo **Resposta** de cada item, e façam commit
no repositório. Onde houver **Padrão**, o planejamento segue com ele se a pergunta ficar sem
resposta, e a decisão é registrada. Uma resposta curta ("ok, padrão") basta.

Já está decidido e não precisa voltar aqui: as respostas de [`PERGUNTAS.md`](PERGUNTAS.md) (deploy,
grafo de 5 nós, fronteira captura/tutor, 20 letras do modelo, normalização, espelhamento,
proporção da câmera, limiar medido em ADR, LLM `none` na Fase 2) e as mudanças registradas em
[`especificacoes/ACOMODACOES.md`](especificacoes/ACOMODACOES.md).

Situação em 03/12/2026: Fase 1 (Fundação) concluída. CI, schema e imagens no GHCR funcionando.
Roteiro: [`.paul/ROADMAP.md`](.paul/ROADMAP.md).

---

## G. Gerais (valem para todas as fases)

### G-01 · Calendário
- **Para:** Diogo e Ivaldo
- **Pergunta:** quais são as datas que importam até o fim do semestre? Entregas e avaliações da
  disciplina, a "Semana 8" (experimento com modelo local), a demonstração final e qualquer
  apresentação parcial. Para cada uma, o que precisa estar funcionando.
- **Por quê:** sem datas, o roteiro (Fases 2 a 7) não tem como ser cortado ou priorizado.
- **Resposta:** (Diogo, 08/12/2026) Não há data fixada para nenhuma entrega, avaliação ou
  demonstração. O planejamento tem liberdade para definir o ritmo e a ordem das fases; se a
  disciplina divulgar alguma data, ela é registrada aqui e o roteiro é revisto.

### G-02 · Corte do MVP
- **Contexto:** o risco R-06 diz que as telas do professor e da curadoria podem consumir as 60 h. O
  inventário marca P01–P04 como pós-MVP, e o mínimo de curadoria seria C01/C02.
- **Pergunta:** o que é obrigatório para a nota e o que pode ficar para depois? Proposta de ordem:
  Tutor (2) → Captura (3) → Contas e app do aluno (5) → Catálogo mínimo C01/C02 (4) → Envelope (7)
  → Professor (6, pós-MVP).
- **Padrão:** a ordem acima.
- **Resposta:** (Diogo, 08/12/2026) De acordo com a proposta, sem mudanças: Tutor (2) → Captura (3)
  → Contas e app do aluno (5) → Catálogo mínimo C01/C02 (4) → Envelope (7) → Professor (6,
  pós-MVP).

### G-03 · Quem executa cada fase
- **Pergunta:** os planos de cada fase são executados por quem? (a) um operador conduz todas as
  fases com o agente e vocês revisam; (b) cada um conduz as fases dos seus módulos (Diogo: tutor e
  captura; Ivaldo: catálogo e progresso); (c) misto. Quem revisa os PRs de quem?
- **Por quê:** muda o tamanho dos planos, o fluxo de PR e quem responde às dúvidas durante a
  execução.
- **Resposta:** (Diogo, 08/12/2026) Opção (c), misto. Quem revisa os PRs de quem ainda não foi
  definido.

### G-04 · Proteção da `main` (A-05)
- **Contexto:** o check `ci-ok` já existe no GitHub, e todos são admin.
- **Pergunta:** quem ativa a regra (PR + `ci-ok` obrigatórios, sem revisão obrigatória) e quando?
  Depois de ativada, até as respostas deste arquivo passam a ir por PR.
- **Padrão:** ativar depois que este arquivo for respondido.
- **Resposta:** (Diogo, 08/12/2026) Não precisa ser uma pessoa específica: qualquer um dos
  administradores pode ativar a regra.

### G-05 · Visibilidade das imagens (A-03)
- **Pergunta:** alguém com acesso confere em *github.com/orgs/ddea-ufpb/packages* se `librai-api` e
  `librai-web` ficaram privados, e dá acesso de leitura ao professor se ele for baixar?
- **Resposta:** (Diogo, 08/12/2026) Eu, Diogo, faço a conferência e dou o acesso de leitura ao
  professor, se ele for baixar as imagens.

### G-06 · Envelope por módulo
- **Contexto:** o README exige que cada módulo entregue sozinho os cinco itens: persistência, API
  com contrato, componente concorrente, desempenho medido e testes. Para o `tutor` e a `captura`
  isso está claro (transação de `record_attempt`, pool de reconhecimento, QS-04). Para o `catalogo` e
  o `progresso`, não.
- **Pergunta (Ivaldo):** qual é, em cada um dos seus módulos, o componente concorrente e a medida de
  desempenho? Proposta:
  - `catalogo`: versão otimista na edição e no status do sinal (REQ-43, `version_conflict`);
    desempenho = p95 de `get_sign`/`list_signs`.
  - `progresso`: matrícula idempotente (REQ-36) sob chamadas simultâneas; desempenho = p95 de
    `list_class_difficulties` com N tentativas.
- **Padrão:** a proposta acima.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão. `catalogo`: componente concorrente é a versão
  otimista na edição e no status do sinal (REQ-43, `version_conflict`); desempenho é o p95 de
  `get_sign`/`list_signs`. `progresso`: componente concorrente é a matrícula idempotente (REQ-36)
  sob chamadas simultâneas; desempenho é o p95 de `list_class_difficulties` com N tentativas.

### G-07 · Testes com pessoas de fora da equipe
- **Pergunta:** haverá teste com alunos ou professores reais (fora Diogo e Ivaldo) antes do fim do
  semestre? Se houver, landmarks e uso do sistema são dados pessoais: é preciso termo de
  consentimento e, talvez, submissão ao comitê de ética. A disciplina já tem orientação para isso?
- **Padrão:** só a equipe e o professor usam o sistema neste semestre.
- **Resposta:** (Diogo, 08/12/2026) Não haverá teste com pessoas de fora da equipe neste semestre.
  Vale o padrão: só a equipe e o professor usam o sistema.

---

## F2. Tutor — primeira fatia (decide_next, grafo, demo no terminal)

### F2-01 · Ordem das 20 letras (`curriculum_order`)
- **Para:** Diogo
- **Contexto:** o REQ-13 monta a sessão com os 5 primeiros sinais publicados em `curriculum_order`.
  O gabarito do Ivaldo dá ordem a sinais lexicais, não a letras.
- **Pergunta:** qual a ordem das 20 letras (`A B C D E F G I L M N O P Q R S T U V W`)? Alfabética,
  das mais fáceis para as mais difíceis (por acurácia do modelo ou por forma da mão) ou outra?
- **Padrão:** alfabética.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: ordem alfabética.

### F2-02 · Toda sessão começa pelas mesmas 5 letras?
- **Contexto:** pelo REQ-13, a sessão pega sempre os 5 primeiros sinais publicados. Quem já domina A–E
  nunca chega ao F. Trilhas personalizadas por histórico estão fora de escopo.
- **Pergunta:** isso é aceitável no MVP? Alternativa simples e determinística: começar pelos 5
  primeiros sinais que o aluno ainda não tem como `mastered` em nenhuma sessão e, se dominou todos,
  voltar ao início. Essa alternativa muda o REQ-13.
- **Padrão:** a alternativa (registrada em ACOMODACOES.md como mudança do REQ-13).
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: a sessão começa pelos 5 primeiros sinais que o
  aluno ainda não domina e volta ao início quando dominar todos. A mudança do REQ-13 vai para
  ACOMODACOES.md.

### F2-03 · Como o `tutor` acessa o banco
- **Contexto:** o `tutor` é dono de `record_attempt`, mas a conexão e o schema ficam em `app/api`.
  Se o pacote `librai_tutor` importar `librai_api`, os dois ficam acoplados em ciclo.
- **Proposta:** o `tutor` declara as operações de que precisa (um repositório como interface), e a
  API entrega a implementação sobre SQLite. Os testes do `tutor` usam um SQLite temporário com o
  mesmo `schema.sql`.
- **Padrão:** a proposta.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: o `tutor` declara o repositório como interface e a
  API entrega a implementação sobre SQLite.

### F2-04 · Revisão dos textos de feedback por alguém fluente em Libras
- **Contexto:** na C-05, a revisão por pessoa fluente ficou "desejável". O texto de `low_confidence`
  fala em "as mãos", e o modelo usa uma mão.
- **Pergunta:** existe alguém (professor, intérprete do LAVID) que possa revisar os 4 textos antes da
  Fase 5? Ajustar `low_confidence` para "Quase lá — tente de novo com a mão bem no centro do
  quadro."?
- **Padrão:** ajustar o texto; sem revisão externa no MVP, registrado como limitação.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: ajustar o texto de `low_confidence` para a versão
  proposta; sem revisão externa no MVP, registrado como limitação.

### F2-05 · Meta de cobertura do QS-05
- **Contexto:** o QS-05 pede cobertura de ramos ≥ 90% em `tutor/` e ≥ 80% no backend. Hoje o CI
  exige 80% no total.
- **Pergunta:** o portão de 90% vale só para `modulos/tutor` (medido à parte no CI)?
- **Padrão:** sim, um segundo limite só para `librai_tutor`.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: um segundo limite de 90% só para `librai_tutor`,
  medido à parte no CI.

---

## F3. Captura (submit_attempt, pool, modelo real)

### F3-01 · Proporção da câmera: qual mecanismo?
- **Para:** Diogo
- **Contexto:** a estratégia foi aceita (normalizar em coordenadas proporcionais aos pixels). Falta
  escolher o mecanismo.
  1. O cliente envia `frame_width` e `frame_height` em `landmarks` (muda o `openapi.yaml`;
     funciona em qualquer câmera).
  2. A captura fixa a proporção (ex.: recorte 4:3 em A02/A03); o payload não muda, mas a tela muda.
- **Padrão:** opção 1.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: opção 1, o cliente envia `frame_width` e
  `frame_height` em `landmarks`.

### F3-02 · Duas mãos no quadro: qual erro?
- **Contexto:** na D-03, duas mãos → pedir nova captura. O contrato não tem um código de erro para
  isso.
- **Pergunta:** qual erro novo usar? Proposta: 422 `multiple_hands`, que não conta como tentativa
  (como `no_hand_detected`).
- **Padrão:** a proposta (muda `openapi.yaml` e entra em ACOMODACOES.md).
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: 422 `multiple_hands`, que não conta como
  tentativa.

### F3-03 · Amostras do dataset original nos testes
- **Contexto:** a C-01 prevê validar o modelo carregando-o e predizendo "uma amostra do dataset
  original". O `dataset.csv` são landmarks do Diogo, ou seja, dado pessoal dele.
- **Pergunta:** Diogo autoriza versionar algumas linhas do `dataset.csv` (ex.: 2 por letra, 40 no
  total) como fixture de teste, sob a licença MIT do original?
- **Padrão:** sim, 2 por letra, sem nenhum metadado além da letra.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: autorizo versionar 2 linhas por letra (40 no
  total) do `dataset.csv` como fixture de teste, sem nenhum metadado além da letra.

### F3-04 · Onde fica o modelo e quantos processos
- **Proposta:**
  - `modulos/captura/modelos/librai_rf.joblib`, junto com `LICENSE-librai-original` (MIT e
    copyright);
  - a API roda com **1** processo uvicorn e o pool usa `RECOGNIZER_WORKERS` processos. Vários
    workers do uvicorn multiplicariam o pool e a memória (11 MB de modelo por processo).
- **Padrão:** a proposta.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: modelo em `modulos/captura/modelos/` com a licença
  do original; 1 processo uvicorn e pool de `RECOGNIZER_WORKERS` processos.

### F3-05 · Coleta das fixtures (D-04)
- **Contexto:** 5 letras × 20 tentativas (5 por mão de cada participante), termos assinados fora do
  Git.
- **Perguntas:**
  1. Quais 5 letras?
  2. Com qual ferramenta: um script Python reaproveitando o `collect.py` do original (rápido, mas não
     é o caminho do navegador) ou uma página de coleta no próprio app web (mede o caminho real, mas
     só existe na Fase 5)?
  3. Quando? Os termos já foram assinados?
- **Padrão:** as 5 primeiras de F2-01; página de coleta mínima feita na Fase 3 só para isso;
  coleta logo depois.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: as 5 primeiras letras de F2-01 (A, B, C, D, E);
  página de coleta mínima feita na Fase 3 só para isso; coleta logo depois. Se os termos já foram
  assinados: não informado.

---

## F4. Catálogo e curadoria

### F4-01 · Referência visual das 20 letras (L-08)
- **Para:** Ivaldo (com Diogo)
- **Contexto:** para publicar, o REQ-41 exige `reference_media` com `license` e
  `consent_confirmed`, e o REQ-44 só aceita `video/mp4` ou `video/webm`. O original usa imagens
  (`assets/references/A.png`).
- **Perguntas:**
  1. A referência de cada letra vem de onde: imagens do original, vídeos novos gravados pela equipe
     ou outra fonte licenciada?
  2. Quem aparece nelas, e essa pessoa assina consentimento de uso da imagem?
  3. Aceitamos `image/png` em `reference_media` (muda REQ-44 e o OpenAPI) ou convertemos as imagens
     em vídeos curtos?
- **Padrão:** vídeos curtos gravados por um integrante, com termo assinado; REQ-44 inalterado.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: vídeos curtos gravados por um integrante, com
  termo assinado; REQ-44 inalterado. Quem aparece nos vídeos ainda será definido, e o termo ainda
  não foi assinado. Como não temos, por ora, uma pessoa fluente em Libras, os vídeos não terão essa
  validação, e isso fica registrado como limitação.

### F4-02 · Textos obrigatórios de cada letra
- **Contexto:** para publicar, também é preciso `description_text`, e todo sinal mostra
  `regional_variant` e `source_credit` (REQ-34, REQ-41).
- **Perguntas:** quem escreve a descrição de cada letra (forma da mão, orientação da palma)? Qual o
  valor de `regional_variant` para o alfabeto manual ("Nacional")? Qual o texto de `source_credit`?
- **Padrão:** Diogo escreve as descrições; `regional_variant = "Nacional"`;
  `source_credit = "Equipe LibrAI (DINF00071/UFPB)"`.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: Diogo escreve as descrições;
  `regional_variant = "Nacional"`; `source_credit = "Equipe LibrAI (DINF00071/UFPB)"`.

### F4-03 · Quem faz a curadoria
- **Contexto:** o ciclo é `draft → in_review → published`, com `reviewed_by`.
- **Perguntas:** quem tem papel `admin` na demonstração? A revisão precisa ser de pessoa diferente
  de quem criou o sinal? Existe alguém fluente em Libras para revisar?
- **Padrão:** Diogo e Ivaldo como admin; revisor diferente do autor (cada um revisa o do outro).
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: Diogo e Ivaldo como admin; cada um revisa o sinal
  criado pelo outro. Não temos, por ora, uma pessoa fluente em Libras para revisar.

### F4-04 · Destino do corpus VLibras e do gabarito no MVP
- **Contexto:** pela B-04, as glosas lexicais não geram tentativa nem ganham rótulo fictício, e no
  DDL atual elas não cabem em `sign`. Opções:
  1. Ficam fora do sistema no MVP: o corpus e o gabarito são entregas do Trabalho da disciplina.
  2. Nova tabela de material de estudo, só leitura em A07: muda o DDL, o OpenAPI e a tela.
  3. Página estática gerada do `corpus.jsonl`, fora do banco.
- **Padrão:** opção 1.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: opção 1. O corpus VLibras e o gabarito ficam fora
  do sistema no MVP, como entregas do trabalho da disciplina.

### F4-05 · Licença dos dados do VLibras
- **Contexto:** `FONTE.md` diz "licença específica dos dados a verificar". Os dados do Wikcionário
  são CC BY-SA 4.0.
- **Pergunta:** alguém confirmou a licença dos dados do VLibras (LAVID/UFPB)? Só importa se o corpus
  aparecer no sistema (F4-04 opções 2 ou 3).
- **Resposta:** (Ivaldo, 10/12/2026) Não confirmada: o `FONTE.md` continua com a licença dos dados do
  VLibras a verificar. Não bloqueia o MVP, porque o corpus não aparece no sistema (F4-04, opção 1).
  Precisa ser confirmada antes de adotar a opção 2 ou 3.

### F4-06 · Onde ficam os vídeos enviados
- **Proposta:** em `/data/media` no volume `librai-data`, servidos pela própria API com
  autenticação, até 50 MB (REQ-44). Sem serviço de arquivos externo.
- **Padrão:** a proposta.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: vídeos em `/data/media` no volume `librai-data`,
  servidos pela própria API com autenticação, até 50 MB.

---

## F5. Contas, consentimento e app do aluno

### F5-01 · Câmera no celular exige HTTPS
- **Contexto:** o navegador só libera a câmera em origem segura (`https` ou `localhost`). Um celular
  acessando o notebook pela rede (`http://192.168.x.x:3000`) **não** consegue abrir a câmera.
- **Pergunta:** como a demonstração no celular vai acontecer? (a) certificado local (`mkcert`) e
  proxy HTTPS no Compose; (b) túnel HTTPS temporário (ex.: Cloudflare Tunnel); (c) demonstração só
  no desktop.
- **Padrão:** (a), com o serviço de proxy só para a demonstração.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: (a), certificado local e proxy HTTPS no Compose,
  só para a demonstração.

### F5-02 · Segredo da sessão
- **Contexto:** o cookie `librai_session` precisa de uma chave secreta, e o DDL não tem tabela de
  sessões.
- **Proposta:** cookie assinado com `LIBRAI_SECRET_KEY` (aleatória, 32+ bytes), lida do ambiente,
  nunca no repositório nem na imagem. Na demo, ela fica num `.env` local, que o `.dockerignore` já
  exclui. Trocar a chave desloga todos.
- **Pergunta:** de acordo? Quem guarda a chave da demonstração?
- **Padrão:** a proposta; quem roda a demo gera a chave.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: de acordo com a proposta; quem roda a demo gera a
  chave.

### F5-03 · Texto do termo de consentimento da câmera
- **Contexto:** o consentimento `camera_processing` é versionado (REQ-08, REQ-12).
- **Pergunta:** quem escreve o texto da versão 1 do termo? Alguém da UFPB revisa (LGPD)?
- **Padrão:** a equipe escreve, com base no ADR-0002 (só landmarks, nada salvo); sem revisão
  jurídica no MVP.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: a equipe escreve o texto com base no ADR-0002; sem
  revisão jurídica no MVP.

### F5-04 · Primeiro administrador
- **Contexto:** o C4 prevê `python -m librai.create_admin` no contêiner `api`.
- **Pergunta:** os dados (e-mail e senha) vêm de variáveis de ambiente ou de um prompt interativo?
- **Padrão:** prompt interativo (`docker compose exec api python -m librai_api.create_admin`), sem
  senha em variável de ambiente.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: prompt interativo, sem senha em variável de
  ambiente.

### F5-05 · Identidade visual e aparelhos de teste
- **Perguntas:**
  1. Há identidade visual a seguir (nome, logo, cores do LAVID/UFPB) ou a interface é criada do
     zero?
  2. Quais aparelhos reais servem de teste (modelo do celular "de entrada" do R-02, navegador)?
  3. Alguém testa com leitor de tela (WCAG 2.2 AA)?
- **Padrão:** visual próprio e sóbrio; um Android intermediário de um integrante + desktop Chrome;
  testes automáticos de acessibilidade, sem teste manual com leitor de tela.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: visual próprio e sóbrio; um Android intermediário
  de um integrante + desktop Chrome; testes automáticos de acessibilidade, sem teste manual com
  leitor de tela.

### F5-06 · Next 15 ou Next 16 (revisão prevista na A-08)
- **Contexto:** a A-08 manteve o Next 15 e marcou a revisão para antes da Fase 5.
- **Pergunta:** a stack fixada em `metas-e-restricoes.md` pode mudar para Next 16, se a atualização
  passar no CI?
- **Padrão:** avaliar no início da Fase 5; mudar só se o build e os testes passarem sem reescrita.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: avaliar no início da Fase 5 e mudar só se o build e
  os testes passarem sem reescrita.

### F5-07 · Exclusão de conta (L-07)
- **Contexto:** a proposta provisória é apagar em cascata sessões e tentativas e manter o `consent`
  por 5 anos. Não há tela para isso.
- **Pergunta:** fica fora do MVP (só por comando de admin) ou ganha tela?
- **Padrão:** fora do MVP; comando de admin documentado.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: fora do MVP, com comando de admin documentado.

---

## F6. Progresso e painel do professor (pós-MVP)

### F6-01 · Entra no semestre?
- **Pergunta:** P01–P04 (turmas, alunos, desempenho, dificuldades) entram na demonstração final? Se
  entrarem, o professor da disciplina faz o papel de professor numa turma de teste?
- **Padrão:** só se sobrar tempo após a Fase 7; senão, documentado como pós-MVP.
- **Resposta:** (Ivaldo, 10/12/2026) Ok, padrão: P01–P04 só entram se sobrar tempo após a Fase 7;
  senão, ficam documentados como pós-MVP.

---

## F7. Envelope medido (QS-01 a QS-04)

### F7-01 · Onde as medições rodam e onde ficam os resultados
- **Contexto:** QS-01 (100 interrupções com `kill -9`), QS-02 (Schemathesis nas 34 operações),
  QS-03 (500 execuções concorrentes) e QS-04 (Locust, 10 sessões) são lentos demais para todo push.
- **Proposta:** scripts em `scripts/medicoes/`, rodados sob demanda na máquina de referência (D-06);
  resultados versionados em `medicoes/AAAA-MM-DD/` com ambiente e commit. O CI roda só versões
  curtas (ex.: 10 interrupções, 50 execuções).
- **Padrão:** a proposta.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: scripts em `scripts/medicoes/`, rodados sob
  demanda, com resultados versionados em `medicoes/AAAA-MM-DD/`; o CI roda só versões curtas.

### F7-02 · Segunda consulta do `check_integrity.sql`
- **Contexto:** hoje o script detecta só posição × resultados (QS-01). Uma tentativa `REPEAT` gravada
  sem incremento de `version` passa despercebida.
- **Pergunta:** o QS-01 ganha uma segunda consulta para isso?
- **Padrão:** sim.
- **Resposta:** (Diogo, 08/12/2026) Ok, padrão: sim, o QS-01 ganha a segunda consulta.

---

## Para o Diogo: reconhecimento das letras em tempo real

### F3-06 · Como fazer a leitura em tempo real pela câmera
- **Para:** Diogo (de Ivaldo, 10/12/2026)
- **Contexto:** o projeto é reconhecimento em tempo real pela câmera do usuário. A especificação atual
  descreve uma captura de cerca de 3 s por tentativa, com a média das probabilidades dos quadros.
- **Direcionamento proposto:**
  1. O aluno abre a câmera e se vê na tela; o MediaPipe extrai os pontos da mão a cada quadro, no
     navegador.
  2. O app mantém um buffer com os **últimos 30 quadros** (entra um novo, sai o mais antigo).
  3. A **diferença entre os vetores** dos pontos de um quadro para o outro mostra se a mão está em
     movimento ou parada.
  4. Com a mão parada, a **posição atual dos pontos** define a letra: o app envia os 30 quadros em
     `submit_attempt`, sem botão de gravar, e mostra a resposta.
- **O que não muda:** o modelo atual (20 letras estáticas, sem retreino) e o envio só de landmarks.
  30 quadros cabem no contrato (mínimo de 10 com mão, máximo de 90).
- **Fica para depois:** reconhecer pelo próprio movimento (J, Z e, mais à frente, palavras) exige um
  modelo treinado com sequências de quadros.
- **Perguntas:**
  1. De acordo com esse fluxo para a Fase 3?
  2. A letra reconhecida deve aparecer ao vivo, antes de contar como tentativa? Se sim, é melhor uma
     rota que só reconhece, sem gravar, ou rodar o modelo no navegador?
  3. Qual limite de variação entre quadros conta como "mão parada"? Sugestão: medir com as fixtures
     da F3-05.
- **Resposta:**

---

## Registro de respostas

| Id | Respondido por | Data | Decisão resumida | Vira |
|---|---|---|---|---|
| G-01 | Diogo | 08/12/2026 | Sem datas fixadas; o planejamento define o ritmo | Planos das fases |
| G-02 | Diogo | 08/12/2026 | Ordem proposta aceita: 2 → 3 → 5 → 4 → 7 → 6 (pós-MVP) | `.paul/ROADMAP.md` |
| G-03 | Diogo | 08/12/2026 | Execução mista; revisão de PRs a definir | `.paul/PROJECT.md` |
| G-04 | Diogo | 08/12/2026 | Qualquer administrador ativa a proteção da `main` | `.paul/PROJECT.md` |
| G-05 | Diogo | 08/12/2026 | Diogo confere a visibilidade e dá acesso ao professor | `.paul/STATE.md` (pendência A-03) |
| G-06 | Ivaldo | 10/12/2026 | Padrão: versão otimista no `catalogo`; matrícula idempotente no `progresso`; p95 em ambos | Planos das Fases 4 e 6 |
| G-07 | Diogo | 08/12/2026 | Sem testes com pessoas de fora da equipe | `.paul/PROJECT.md` |
| F2-01 | Diogo | 08/12/2026 | Padrão: ordem alfabética das 20 letras | Plano da Fase 2 |
| F2-02 | Diogo | 08/12/2026 | Padrão: sessão começa pelos 5 primeiros sinais não dominados | `ACOMODACOES.md` (REQ-13) |
| F2-03 | Diogo | 08/12/2026 | Padrão: repositório como interface no `tutor`, implementação na API | Plano da Fase 2 |
| F2-04 | Diogo | 08/12/2026 | Padrão: novo texto de `low_confidence`; sem revisão externa | Plano da Fase 2; limitação registrada |
| F2-05 | Diogo | 08/12/2026 | Padrão: limite de 90% só para `librai_tutor` | CI (plano da Fase 2) |
| F3-01 | Diogo | 08/12/2026 | Padrão: `frame_width`/`frame_height` no payload | `openapi.yaml`; `ACOMODACOES.md` |
| F3-02 | Diogo | 08/12/2026 | Padrão: 422 `multiple_hands`, não conta como tentativa | `openapi.yaml`; `ACOMODACOES.md` |
| F3-03 | Diogo | 08/12/2026 | Padrão: autorizadas 2 linhas por letra do `dataset.csv` como fixture | Plano da Fase 3 |
| F3-04 | Diogo | 08/12/2026 | Padrão: modelo em `modulos/captura/modelos/`; 1 uvicorn + pool | Plano da Fase 3 |
| F3-05 | Diogo | 08/12/2026 | Padrão: letras A–E; página de coleta na Fase 3; termos: não informado | Plano da Fase 3 |
| F4-01 | Ivaldo | 10/12/2026 | Padrão: vídeos gravados pela equipe com termo; quem grava a definir | Plano da Fase 4 |
| F4-02 | Ivaldo | 10/12/2026 | Padrão: Diogo escreve as descrições; variante "Nacional" | Plano da Fase 4 |
| F4-03 | Ivaldo | 10/12/2026 | Padrão: Diogo e Ivaldo admin, revisão cruzada | Plano da Fase 4 |
| F4-04 | Ivaldo | 10/12/2026 | Padrão: corpus e gabarito fora do sistema no MVP | Plano da Fase 4 |
| F4-05 | Ivaldo | 10/12/2026 | Licença dos dados do VLibras não confirmada; não bloqueia o MVP | Pendência |
| F4-06 | Ivaldo | 10/12/2026 | Padrão: vídeos em `/data/media`, servidos pela API | Plano da Fase 4 |
| F5-01 | Diogo | 08/12/2026 | Padrão: certificado local + proxy HTTPS no Compose para a demo | Plano da Fase 5 |
| F5-02 | Diogo | 08/12/2026 | Padrão: cookie assinado com `LIBRAI_SECRET_KEY`; quem roda a demo gera a chave | Plano da Fase 5 |
| F5-03 | Diogo | 08/12/2026 | Padrão: a equipe escreve o termo; sem revisão jurídica | Plano da Fase 5; limitação registrada |
| F5-04 | Diogo | 08/12/2026 | Padrão: `create_admin` por prompt interativo | Plano da Fase 5 |
| F5-05 | Diogo | 08/12/2026 | Padrão: visual próprio; Android intermediário + Chrome; acessibilidade automática | Plano da Fase 5 |
| F5-06 | Diogo | 08/12/2026 | Padrão: avaliar o Next 16 no início da Fase 5 | Plano da Fase 5 |
| F5-07 | Diogo | 08/12/2026 | Padrão: exclusão de conta fora do MVP, por comando de admin | Plano da Fase 5 |
| F6-01 | Ivaldo | 10/12/2026 | Padrão: P01–P04 só se sobrar tempo após a Fase 7 | `.paul/ROADMAP.md` |
| F7-01 | Diogo | 08/12/2026 | Padrão: medições sob demanda, resultados em `medicoes/` | Plano da Fase 7 |
| F7-02 | Diogo | 08/12/2026 | Padrão: segunda consulta no `check_integrity.sql` | Plano da Fase 7 |

*Ao responder, atualizem esta tabela. As decisões entram em `.paul/PROJECT.md` e nos planos das
fases; mudanças no texto das specs entram em `especificacoes/ACOMODACOES.md`.*
