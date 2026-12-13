# 02 · RAG

Como dar ao modelo dados que ele não conhece: dividir documentos, indexar vetores, buscar, reordenar e citar a fonte da resposta.

![Mapa do módulo RAG](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Chunking](chunking/README.md) | R1 | verificado | Como dividir documentos longos em pedaços (chunks) antes de gerar os embeddings. Mostra por que pedaços sem contexto se confundem entre si, por que os cortes por tamanho fixo quebram respostas ao meio e como um prefixo de contexto devolve ao pedaço o que a divisão tirou. |
| Vector database | R2 | a fazer | — |
| Reranking | R2 | a fazer | — |
| RAG multimodal | R3 | a fazer | — |
| Busca vetorial | R1 | a fazer | — |
| Busca híbrida (BM25) | R2 | a fazer | — |
| Citações | R2 | a fazer | — |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

_A preencher quando o módulo tiver ao menos dois conceitos escritos._
