# Regras de normalização

<!-- gerado pelo coletor.py: não editar -->

## Como reproduzir

```
python coletor.py --offline
python -m unittest -v
```

## Fontes e proveniência

| Fonte | URL | Coletado em | Licença ou termos |
|---|---|---|---|
| Repositório VLibras (glosas por campo) | https://repositorio.vlibras.gov.br/api/tagsigns | 2026-11-29 | [Termos da Suíte VLibras](https://www.vlibras.gov.br/privacy.html); não declaram licença de reuso para a lista de glosas |
| WikiLibras (inspeção) | https://wikiback.vlibras.gov.br/dictionary-published/1 | 2026-11-30 | mesmos termos |
| Wikcionário em português | https://pt.wiktionary.org/w/api.php (`action=parse`) | 2026-11-29, 2026-11-30 | CC BY-SA 4.0 (Wikcionário em português); `campos.url_verbete` aponta a revisão exata, com autoria no histórico |

Intervalo entre chamadas, em segundos: `{"repositorio.vlibras.gov.br": 1.0, "www.vlibras.gov.br": 1.0, "wikiback.vlibras.gov.br": 1.5, "pt.wiktionary.org": 1.0}`. HTTP 429 respeita `Retry-After`.

Os arquivos de `bruto/` **não são cópia integral** das respostas, para não publicar dado pessoal. Wikcionário: ficam o título, a revisão, os títulos de seção, as definições em português e só os exemplos revisados (`exemplos_aprovados.txt`, por assinatura SHA-256); os demais viram uma marca vazia. WikiLibras: sem os campos de usuário. O original de cada verbete está na revisão apontada por `url_verbete`.

## Números

- Itens recebidos (glosa × campo): 1795
- Itens no corpus: 161
- Linhas em descartes.jsonl: 1634 (inclui duplicatas fundidas)

| Campo semântico | Glosas recebidas | No corpus |
|---|---|---|
| ANIMAIS | 138 | 19 |
| COMIDAS E BEBIDAS | 229 | 16 |
| CORPO | 198 | 19 |
| ESPORTE OU DIVERSÃO | 136 | 17 |
| FAMÍLIA | 52 | 8 |
| LUGARES | 351 | 13 |
| NATUREZA | 235 | 24 |
| PROFISSÃO OU TRABALHO | 217 | 13 |
| SENTIMENTOS | 91 | 25 |
| VESTUÁRIO E MODA | 148 | 7 |

## Regras (uma por linha)

| Regra | Nome | O que faz | Item do bruto que motivou | Afetados |
|---|---|---|---|---|
| R01 | `glosa_desambiguada` | descarta glosa com '&' | BURRO&TOLO (campo ANIMAIS) | 396 itens |
| R02 | `glosa_intensidade` | descarta glosa com '(+)'/'(-)' | ÁGUA(+) (campo COMIDAS E BEBIDAS) | 11 itens |
| R03 | `glosa_composta` | descarta glosa com '_' | CACHORRO_QUENTE (campo ANIMAIS) | 380 itens |
| R04 | `glosa_nao_alfabetica` | descarta glosa com número ou símbolo | nenhum item nos 10 campos | 0 itens |
| R05 | `glosa_longa` | descarta glosa > 60 caracteres | contrato sign.gloss (modelo-dados.md) | 0 itens |
| R06 | `fora_da_amostra` | consulta no máximo 90 glosas elegíveis por campo (ordem SHA-1) | campo LUGARES (centenas de glosas) frente ao custo de uma requisição por verbete no Wikcionário | 197 itens |
| R07 | `deduplica_glosa` | mesma glosa em vários campos vira um item com todos os campos | nenhum item nos 10 campos; protege a exigência de não duplicar | 0 itens |
| R08 | `verbete_ausente` | descarta glosa sem verbete | HIPOTÁLAMO (campo CORPO) | 4 itens |
| R09 | `sem_portugues` | descarta verbete sem seção em português | RESORT (campo LUGARES) | 1 itens |
| R10 | `sem_definicao` | descarta seção em português sem lista de definições | RINS (campo CORPO) | 6 itens |
| R11 | `texto_colapsado` | Unicode NFC, espaços e quebras colapsados, espaço antes de pontuação removido | abelha: a definição vem partida em vários elementos HTML | 325 transformações |
| R12 | `rotulo_separado` | tira o rótulo entre parênteses da definição e guarda em campos.rotulos | abelha: '(entomologia) designação genérica...' | 458 definições |
| R13 | `exclui_sentido_marcado` | ignora sentidos figurados, gíria, coloquiais, pejorativos ou antigos | cachorro: '(Pejorativo) indigno ou de mau caráter'; barriga: '(figurado) gravidez'; AVALANCHE: '(Derivação: sentido figurado)' escrito dentro da definição | 70 definições |
| R14 | `somente_substantivo` | se o verbete tem sentidos de substantivo, só eles valem | cachorro: o adjetivo 'bastante intenso' (frio pra cachorro) vinha antes do animal | 106 verbetes |
| R15 | `exemplo_sem_aspas` | remove aspas externas do exemplo | braço: exemplo entre aspas no próprio itálico | 8 exemplos |
| R16 | `exemplo_invalido` | ignora exemplo com menos de 3 palavras ou sem a palavra do verbete | amor: o primeiro itálico da citação é o título da obra | 4 exemplos |
| R17 | `sem_significado_e_exemplo` | descarta glosa sem sentido não marcado com definição e exemplo | abelha: duas definições e nenhum exemplo | 605 itens |
| R18 | `sentido_distante` | ignora sentidos depois do 3º de cada classe | água: o único exemplo literal estava no 20º sentido (transparência de pedras); braço: 4º (de móvel) | 463 definições |
| R19 | `classe_sem_numero` | tira o número de homônimo do nome da classe gramatical | MOLHO: 'Substantivo¹'; PRODUTOR: 'Substantivo2' | 1 itens |
| R20 | `exemplo_cita_pessoa` | recusa exemplo que nomeia ou identifica uma pessoa (lista revisada); usa outro exemplo revisado ou descarta o item | ABOBRINHA e TERREMOTO: o exemplo citava criança, com nome e idade | 44 itens |

## Exploração dos 20 verbetes (antes de automatizar)

| Glosa | WikiLibras: significado / exemplo preenchidos | Wikcionário: definições | com exemplo |
|---|---|---|---|
| ABELHA | 0 / 0 | 2 | 0 |
| GATO | 0 / 0 | 13 | 0 |
| CACHORRO | sem entrada exata | 15 | 2 |
| ARARA | 0 / 0 | 4 | 1 |
| ABACATE | 0 / 0 | 1 | 1 |
| ÁGUA | 0 / 0 | 20 | 4 |
| BARRIGA | 0 / 0 | 5 | 3 |
| BRAÇO | 0 / 0 | 4 | 1 |
| AVÔ | 0 / 0 | 1 | 0 |
| IRMÃ | 0 / 0 | 3 | 0 |
| AEROPORTO | 0 / 0 | 1 | 1 |
| ÁRVORE | 0 / 0 | 3 | 1 |
| ADVOGADO | 0 / 0 | 6 | 0 |
| ALEGRIA | 0 / 0 | 2 | 0 |
| AMOR | 0 / 0 | 1 | 1 |
| CAMISA | 0 / 0 | 4 | 0 |
| ESCOLA | 0 / 0 | 4 | 0 |
| FAMÍLIA | 0 / 0 | 6 | 2 |
| FUTEBOL | 0 / 0 | 2 | 1 |
| SAPATO | 0 / 0 | 1 | 0 |

Dos 20 verbetes, o WikiLibras trouxe significado e exemplo vazios (`task_description` e `example` nulos) em 19 e não tem entrada exata em 1. Por isso esses dois campos vêm do Wikcionário.

## Limitações conhecidas

- O Wikcionário descreve a palavra em português, não o sinal. Em homônimos o sentido escolhido pode não ser o do campo semântico (BOTÃO como flor em vestuário, SERRA como ferramenta em natureza). Nenhuma regra decide isso com certeza; `campos.sentido_indice` e `campos.campos_semanticos` permitem revisar.
- Glosas com `&` ou `_` ficam de fora, o que elimina muitos sinais compostos.
- Só entram verbetes com exemplo de uso, e só as primeiras glosas de cada campo em ordem SHA-1.
- A revisão de dados pessoais (R20) foi feita por leitura, com um assistente de IA; vale conferir. Exemplo ainda não revisado fica de fora.
- Os commits anteriores a essa revisão continuam no histórico do Git com os textos antigos.
- Os termos da Suíte VLibras não declaram licença de reuso para a lista de glosas.
