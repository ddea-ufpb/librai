# Critérios de rotulagem do gabarito

Quem rotula é uma pessoa, olhando **só o texto do verbete** (o mesmo que o modelo vai receber na
Etapa 2). Nenhuma saída de modelo pode ter sido vista antes.

A dificuldade aqui é **conceitual** (entender o que o sinal nomeia). Não é dificuldade motora: este
recorte não coleta a descrição da execução do sinal.

## `nivel_dificuldade`

Responda as duas perguntas sobre o `significado`. O nível sai das respostas.

| # | Pergunta | Responda "sim" quando |
|---|---|---|
| 1 | Designa algo que se pode ver ou tocar? (`designa_concreto`) | é um ser, objeto, alimento, parte do corpo, lugar ou pessoa em um papel. "Não" para sentimento, qualidade, ação, relação, área de conhecimento |
| 2 | Dá para entender sem nenhum conceito especializado? (`entende_sem_especialista`) | alguém sem estudo na área entende a definição. Nome científico entre parênteses, que pode ser pulado, não conta. "Não" se entender depende de um termo técnico |

| Respostas "sim" | `nivel_dificuldade` |
|---|---|
| 2 | `basico` |
| 1 | `intermediario` |
| 0 | `avancado` |

Em dúvida real em uma pergunta, responda "não".

## `pre_requisitos`

Lista de glosas **do corpus** que o estudante precisa conhecer antes deste sinal. X é pré-requisito
de Y quando as três valem:

1. X está no corpus;
2. a definição de Y não se explica sem X, por uma destas relações: Y é um **tipo de** X; Y é **parte
   de** X; Y é **formado por** X (o conjunto definido pelos seus elementos); Y é quem **trabalha em/com** X ou o lugar **onde se faz** X; Y é um **parentesco definido a
   partir de** X;
3. X não é Y nem sinônimo de Y.

Aparecer escrito na definição não basta, e não aparecer não exclui. No máximo 3, os mais diretos.
Lista vazia (`[]`) significa "nenhum"; `null` significa "ainda não rotulado".

## Uso no módulo

`gloss` é o nome de `sign.gloss` no contrato de dados. `nivel_dificuldade` e `pre_requisitos` servem
para definir `sign.curriculum_order`: pré-requisitos primeiro e, em empate, `basico` →
`intermediario` → `avancado`.

## Como rotular

```
python gabarito.py rotular
python gabarito.py conferir
git add gabarito.jsonl
git commit -m "catalogo: gabarito rotulado a mao"
git push
```

Esse commit precisa existir **antes** da primeira execução do enriquecedor.

## Sorteio

Sorteio original: `random.Random(20261129).sample(corpus ordenado por chave, 40)` (commit `b3a12b3`).
Depois da retirada de exemplos com dado pessoal, quem continuou no corpus ficou no gabarito, na mesma
posição; só as vagas dos itens removidos foram sorteadas de novo, com a mesma semente, entre os itens que
não estavam no sorteio. Ver `gabarito.py`.
