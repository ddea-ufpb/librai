**Aluno: Ivaldo Pureza Freire Júnior**

**Projeto: LibrAI**

**Data: 20/11/2026**

**Fonte: Suíte VLibras (LAVID/UFPB) + Wikcionário em português — o mesmo par que o dicionário do portal VLibras usa para montar cada verbete.**
- API do repositório VLibras: glosa do sinal e campo semântico.
- Wikcionário: significado e exemplo de uso de cada palavra.

**URL: https://repositorio.vlibras.gov.br/api (endpoints `/tags` e `/tagsigns?tag=<CAMPO>`) e https://pt.wiktionary.org/w/api.php**

**Recorte: Sinais em Libras organizados por campo semântico (10 campos concretos: animais, comidas e bebidas, corpo, esporte, família, lugares, natureza, profissões, sentimentos, vestuário), cada um com significado e exemplo de uso. Os dados serão usados depois por um agente com modelo local para classificar a dificuldade de aprendizagem e identificar pré-requisitos de cada sinal.**

**Termos de uso: https://www.vlibras.gov.br/privacy.html**

**Licença: Wikcionário, CC BY-SA 4.0 (com atribuição e link da revisão em cada registro). VLibras: licença específica dos dados a verificar; o código da suíte é LGPL-3.0.**

## Atualização na coleta (29 e 30/11/2026)

- O WikiLibras também foi investigado: em 19 de 20 verbetes os campos de significado e exemplo vieram vazios (o outro não tem entrada exata). A afirmação acima de que o portal usa o Wikcionário não foi confirmada.
- Licença do Wikcionário confirmada pela própria API: ver `coleta/bruto/`.
- Resultado: 161 registros em [`coleta/corpus.jsonl`](coleta/corpus.jsonl); regras, números e limitações em [`coleta/REGRAS.md`](coleta/REGRAS.md).
