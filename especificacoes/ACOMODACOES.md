# Acomodações das especificações

Registro de como as especificações de Diogo e de Ivaldo foram combinadas no projeto e de cada
ponto em que o texto original mudou, ou vai mudar, para ficar coerente com as decisões da equipe.
As perguntas e respostas de origem estão em [`PERGUNTAS.md`](../PERGUNTAS.md) (respostas de
Diogo e Ivaldo, 01/12/2026) e de [`PERGUNTAS-FASES.md`](../PERGUNTAS-FASES.md) (08 e 10/12/2026). O estado do planejamento fica em `.paul/`.

## 1. Como as especificações se combinam

| Fonte | Papel no projeto | Como entra no código |
|---|---|---|
| `diogo-carvalho/arquitetura/` (metas, C4, ADR-0001..0008, REQ-01..61, QS-01..05) | Base normativa da arquitetura | Os ADRs são decisões fechadas. A ADR-0008 (máx. 3 tentativas) é exceção explícita à AC-2 do FI-01 e não deve ser "corrigida" de volta |
| `diogo-carvalho/arquitetura/contratos/modelo-dados.md` | DDL único do sistema | Copiado literalmente em `app/api/src/librai_api/db/schema.sql`; um teste falha se a cópia divergir da spec (plano 01-02) |
| `diogo-carvalho/arquitetura/contratos/openapi.yaml` | Contrato da API (34 operações) | Validado no CI (`openapi-spec-validator`); título e versão da API conferidos por teste |
| `diogo-carvalho/telas/` | Fichas das 18 telas | Entram na Fase 5 (app do aluno) e seguintes |
| `ivaldo-freire/coleta/` (VLibras + Wikcionário, gabarito de 40 itens) | Corpus do módulo `catalogo` | Insumo de `curriculum_order` e do material de estudo; ver acomodação B-04 |
| `modulos/tutor/` (Glossário IFB, 96 verbetes CM/M) | Trabalho 2 da disciplina | Enriquecimento offline; não roda por requisição nem influencia `decide_next` (C-06) |
| `README.md` | Brief do projeto | Ajustado para concordar com os ADRs (B-02, D-01) e com os responsáveis (B-01) |

Layout que acomoda o README (módulos independentes) e o C4 (uma API, um SQLite): um pacote
`librai_<m>` por módulo em `modulos/<m>/`, a API de composição em `app/api` e o web em `app/web`.

## 2. Acomodações aplicadas no texto (03/12/2026)

| Id | Arquivo | Antes | Depois | Motivo |
|---|---|---|---|---|
| B-02 | `README.md` §"O que o sistema faz" e tabela de módulos | "repetir com dica, repetir sem dica, ou avançar"; tutor "decide repetir, dar dica ou avançar" | Decide repetir ou avançar; a dica é conteúdo do retorno de uma repetição | ADR-0001 tem só `REPEAT`/`ADVANCE`; enum, DDL e tabela de decisão continuam iguais |
| D-01 | `README.md`, módulo `captura` | "valida, enfileira e persiste o registro" | Valida, aguarda vaga no pool (2×N, 503 acima), chama o reconhecedor; sem fila persistente | ADR-0004 e FI-01 §6: sem filas; a gravação é do tutor (D-02) |
| B-01 | `README.md`, coluna "Responsável" | *a definir* | `captura` e `tutor`: Diogo; `catalogo` e `progresso`: Ivaldo | Decisão da equipe; contas e consentimento ficam na API compartilhada, contrato documentado em conjunto |
| D-02 | `README.md`, módulo `tutor` | "mantém o estado da sessão" | Também é o único dono de `record_attempt` | Um único dono da transação sessão + tentativa + resultado (REQ-30) |
| C-01 | `contratos/ferramentas-agente.md` §2, "Modelo" | Treinado com mão esquerda | Uma pessoa, mão direita, quadro espelhado por `cv2.flip`; 4.065 amostras; 20 classes; `scikit-learn==1.7.2`; licença MIT | Informação do autor do modelo |
| C-02 + espelhamento | `contratos/ferramentas-agente.md` §2, "Algoritmo" | Espelhar só se `handedness = Right`; normalização "como no `collect.py`/`train.py`" | Espelhar todo quadro (`x → 1 − x`); normalização explícita (pulso, escala pulso→ponto 9, 42 valores x/y); uma mão por quadro | O original espelha o quadro antes da detecção; o navegador não. Equivalência a provar com fixtures na Fase 3 |
| Proporção da câmera | `contratos/ferramentas-agente.md` §2, "Algoritmo" | — | Pontos levados a coordenadas proporcionais aos pixels antes de normalizar | A escala pulso→ponto 9 em coordenadas normalizadas muda com a proporção (treino em paisagem, celular em retrato). Mecanismo decidido no plano da Fase 3 |
| C-05 | `contratos/ferramentas-agente.md` §4, template `wrong_sign` | "Parece que saiu {recognized_gloss}. Confira a referência de {gloss} e tente de novo." | "O sistema reconheceu {recognized_gloss} nesta tentativa. Quer rever o exemplo e tentar de novo?" | Atribui o resultado ao reconhecedor e não julga variante regional (R-03) |
| ADR-0002 | `README.md` §"Dados e privacidade" | Decisões preliminares: vídeo retido opcionalmente, bucket com URL curta | Imagem nunca sai do navegador; nada de imagem nem `landmarks` persistido; consentimento antes da câmera; agregados com ≥ 3 alunos | O README antecedia a arquitetura; ADR-0002, REQ-11 e o schema já fecharam a questão |
| R-07 | `arquitetura/riscos-e-lacunas.md` | Mão esquerda; espelhar a direita; fora J, Z, H, X | Mão direita, uma pessoa, quadro espelhado; espelhar todo quadro; fora H, J, K, X, Y, Z; fixtures com as duas mãos medem o efeito | C-01, C-02, D-04 |
| F2-02 | `arquitetura/requisitos.md`, REQ-13 | Sessão com os `SESSION_SIZE` primeiros sinais publicados em `curriculum_order` | Primeiro os que o aluno ainda não dominou; completa com os dominados a partir do início; quem dominou todos recomeça | Com a regra antiga, quem domina A–E nunca chega ao F (PERGUNTAS-FASES.md, 10/12/2026) |
| F2-04 | `contratos/ferramentas-agente.md` §4, template `low_confidence` | "…com as mãos bem no centro do quadro." | "…com a mão bem no centro do quadro." | O modelo usa uma mão por quadro |

## 3. Decisões que ainda vão mudar a spec (aplicar no plano indicado)

| Id | Decisão | Onde vai mudar | Quando |
|---|---|---|---|
| B-04 / F4-04 | Glosas lexicais, corpus VLibras e gabarito ficam fora do sistema no MVP (entregas do trabalho da disciplina) | Nada muda no DDL nem em A07; adotar outra opção exige confirmar antes a licença dos dados do VLibras (F4-05) | Decidido em 10/12/2026 |
| C-03 | Grafo de 5 nós, `StateGraph` sem checkpointer | `riscos-e-lacunas.md` L-01 passa a "fechada" | Plano da Fase 2 |
| D-03 | Uma mão por quadro; duas → pedir nova captura | `openapi.yaml` hoje aceita várias mãos por quadro; restringir ou rejeitar com erro definido | Plano da Fase 3 |
| D-07 | Limiar 0,80 provisório; valor final por medição, em ADR | Novo ADR | Fase 3 |
| C-07 | `LIBRAI_LLM_PROVIDER=none` na Fase 2; Ollama `qwen3:1.7b` só como experimento da Semana 8 | `riscos-e-lacunas.md` L-06 | Quando o experimento acontecer |
| F3-01 | `landmarks` ganha `frame_width` e `frame_height` | `openapi.yaml` (`AttemptRequest.landmarks`); `ferramentas-agente.md` §2 | Plano da Fase 3 |
| F3-02 | Duas mãos no quadro → 422 `multiple_hands`, não conta como tentativa | `openapi.yaml` (erros de `submit_attempt`); `requisitos.md` (novo REQ-62) | Plano da Fase 3 |
| F3-06 | Reconhecimento contínuo: buffer de 30 quadros e envio automático quando a mão para (proposta de Ivaldo, aguardando Diogo) | A03, `submit_attempt`, talvez uma rota só de reconhecimento | Antes do plano da Fase 3 |
| F2-01 | `curriculum_order` das 20 letras em ordem alfabética | Seed de desenvolvimento e cadastro do catálogo | Fases 2 e 4 |
| C-04 (demo) | A demo do tutor é `python -m librai_api.demo_tutor`, não `python -m librai_tutor.demo`: ela precisa do schema e do repositório SQLite, que moram na API (F2-03) | Nada na spec (o comando só aparecia no `.paul/PROJECT.md`) | Aplicado no 02-03 (10/12/2026) |
| B-03 | `CONTRATOS.md` (FI-02, com os duplos `FakeRecognizer`/`FakeTutor`), FI-01 de cada integrante e teste de independência | Novos artefatos | Antes da integração da Fase 3 |
| 02-01 (`wrong_sign` sem rótulo) | `RecognitionResult.label = None` é tratado como rótulo diferente (`wrong_sign`), mas o template usa `{recognized_gloss}`, que não existe nesse caso. Texto adotado no código (`librai_tutor/feedback.py`): "O sistema não reconheceu a letra nesta tentativa. Quer rever o exemplo e tentar de novo?" | `contratos/ferramentas-agente.md` §4, linha "Fallback" | Já em uso desde o 02-01 (10/12/2026); o texto da spec muda quando a G-08 for respondida |

## 4. Como registrar uma nova acomodação

1. A pergunta ou divergência entra em `PERGUNTAS.md` (ou numa issue) com id próprio.
2. Decidida, a mudança no texto da spec cita o id, e esta tabela ganha uma linha com antes, depois e motivo.
3. Se a mudança tocar o DDL ou o OpenAPI, a cópia em `app/api` e os testes mudam no mesmo commit.
