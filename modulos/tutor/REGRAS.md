# Coleta do glossário do IFB

Uma transferência do PDF em 30/11/2026. A extração e as reexecuções são locais; não há chamadas por verbete. O extrato bruto datado guarda as linhas dos campos de interesse antes da limpeza, com as quebras originais e páginas impressas. É um extrato textual, não uma cópia integral do livro. O coletor também pode reconstruí-lo do PDF original. SHA-256 do PDF utilizado: `9807942941dd543d8666b345f84e73942d79a7bc5f8227dd53d7072a1b101f47`.

**Amostra explorada (verbetes 1–20):** 0/20 sem título, 0/20 sem configuração de mão e 0/20 sem movimento. ATIVO (13) contém uma indicação explícita de ausência de movimento; isso é informação. ADMINISTRAÇÃO (1) tem alternativas e ALÍQUOTA (6) tem etapas. A expressão “Não há” e os blocos adicionais permanecem no texto. Conceitos em português, imagens e páginas de registro fotográfico ficam fora do recorte.

| Regra | Exemplo do bruto | Quantidade no lote |
|---|---|---:|
| Identificar pela numeração do corpo do livro, em ordem editorial. Gerar a chave a partir da edição e do número. | 1, ADMINISTRAÇÃO | 96 verbetes únicos |
| Selecionar os campos CM e M com as continuações, conservando a ordem. | 10, AQUISIÇÃO | 96 verbetes; 80 têm ao menos um campo em várias linhas |
| Manter no mesmo verbete todas as etapas e alternativas documentadas. | 1 e 4 | 56 verbetes com mais de dois trechos |
| Uniformizar os espaços e juntar as linhas dos trechos para o JSONL. | 9, ANEXOS | 96 verbetes processados |
| Reparar os espaços tipográficos espúrios nos títulos e retirar espaços nas bordas. | 19, AV ALIAÇÃO | 10 títulos alterados |
| Reparar a ligadura de fonte do PDF nos campos selecionados. | 16, AUTORIDADE | 5 verbetes alterados |
| Descartar duplicatas pela chave, ou verbetes sem CM ou M. Registrar origem e motivo de cada descarte. | Controle aplicado inclusive ao 13, cujo movimento tem valor explícito | 0 descartes em 96 candidatos |

**Reprodução:** dentro de `modulos/tutor`, execute `python coletor.py`. Isso recria `corpus.jsonl` e `descartes.jsonl` a partir do extrato em `bruto/`. Para refazer a extração do PDF, use `pypdf==6.13.2` e `python coletor.py --pdf CAMINHO_DO_PDF`. A referência após `#/` na proveniência é o índice no array bruto, contando de zero.

**Gabarito:** `amostra_para_rotular.jsonl` contém os 40 IDs sorteados e os textos, com os rótulos em branco. Para reproduzir o sorteio, rode `python amostrar.py` em uma cópia sem essa ficha. Preencha manualmente `configuracao_mao` e `movimento`, distinguindo mãos, etapas e alternativas quando o verbete fizer essa distinção. Execute `python validar_gabarito.py`; ele cria `gabarito.jsonl` somente se o sorteio, a origem e o preenchimento passarem na validação. Faça o commit do gabarito antes da primeira execução do enriquecedor.
