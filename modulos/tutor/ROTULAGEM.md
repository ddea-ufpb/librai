# Convenção de rotulagem do gabarito

`gabarito.jsonl` traz os 40 itens sorteados por `amostrar.py` (semente `26112026`) com dois rótulos: `configuracao_mao` e `movimento`. Ele foi gerado por `validar_gabarito.py` a partir de `amostra_para_rotular.jsonl`, antes de qualquer execução do enriquecedor.

**Autoria dos rótulos:** proposta gerada com assistência do Claude (Anthropic) em 30/11/2026, a partir apenas do texto do verbete, sem saída de modelo local. Revisão item a item pelo aluno: **concluída em 30/11/2026**, com os 40 rótulos conferidos contra o texto e mantidos sem alteração.

## Por que o rótulo não é a cópia do texto

Separar `CM:` de `M:` é trabalho de parser e fica fora do modelo. O rótulo registra o que exige leitura: a qual mão cada configuração pertence, qual código identifica a configuração e a que tipo de movimento a frase livre corresponde ("Soltar dedo", "Anti-horário", "Mover para os lados opostos, em pequenos arcos").

## Blocos

Cada par `CM:` / `M:` do texto é um bloco. Os blocos aparecem na ordem do texto, separados por ` | `, e os dois campos têm sempre o mesmo número de blocos. O texto não diz se um bloco é etapa de um sinal composto ou variante alternativa do mesmo sinal, então o rótulo não faz essa distinção.

## `configuracao_mao`

Em cada bloco, uma entrada `<mão>:<configuração>` por mão descrita, unidas por ` + `.

| Mão | Quando usar |
|---|---|
| `mao` | uma mão, sem número nem lado |
| `maos` | as duas mãos com a mesma configuração |
| `m1`, `m2` | o texto numera "Mão (1)" e "Mão (2)" |
| `direita`, `esquerda` | o texto nomeia o lado |

A configuração é o código UFSC do trecho, escrito `grupo-número` (`10-3`). Regras de desempate:

- Sem código no trecho, vale a letra como escrita (`mao:S`, item 006). Não se completa o código a partir de outro verbete.
- Duas configurações dadas como alternativa: `A/B` (`mao:7-15/1-7`, item 032).
- Mudança de configuração descrita dentro do campo CM: `A>B` (`m2:C>1-1`, item 040). Mudança descrita só no campo M não altera este rótulo; ela aparece em `movimento` como `abrir` ou `fechar`.
- "Mãos (código)" seguido de detalhe por mão que só muda orientação ou posição continua `maos` (itens 012 e 057).
- Orientação da palma, posição e ponto de contato não entram no rótulo.

## `movimento`

Em cada bloco, um conjunto de tipos do vocabulário abaixo, unidos por `+`. A ordem dentro do bloco não importa; a comparação é por conjunto.

| Tipo | Cobre |
|---|---|
| `nenhum` | "Não há" |
| `deslizar` | deslizar a mão ou os dedos |
| `circular` | circular, ao redor de, orbitar, anti-horário |
| `arco` | em arco, em pequenos arcos |
| `retilineo` | deslocamento em linha: retilíneo, diagonal, abaixar, elevar, mover para a lateral |
| `contato` | encostar, tocar, encaixar, segurar |
| `aproximar` | aproximar uma mão da outra ou do corpo |
| `afastar` | afastar as mãos, mover para lados opostos |
| `abrir` | abrir mão ou dedos, soltar dedo |
| `fechar` | fechar mão ou dedos, unir dedos, pinçar |
| `punho` | girar, torcer, flexionar, dobrar ou mover o punho |
| `alternado` | o texto diz alternado ou alternadamente |

Regras de desempate:

- "Simultâneo e alternado" sem outro verbo recebe só `alternado`.
- "Simultâneo", velocidade, firmeza e número de repetições não entram no rótulo.
- "Transformar a mão de X em Y" conta como `abrir` ou `fechar`, conforme o sentido da mudança.
- "Encaixar" precedido de outro movimento soma os dois (`arco+contato`, item 056).

## Limites conhecidos

- O item 004 descreve em blocos separados as duas mãos do mesmo momento do sinal; o rótulo mantém os três blocos do texto.
- No item 022, o segundo bloco diz "Mão em S" no singular e segue com "horizontais" e as duas mãos; foi rotulado `maos:10-1`.
- No item 047, o segundo bloco descreve duas mãos sem numerá-las; foi rotulado `mao:4-8 + mao:1-1`.
