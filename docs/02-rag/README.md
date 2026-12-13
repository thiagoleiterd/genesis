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
| [Busca vetorial](busca-vetorial/README.md) | R1 | verificado | Como transformar a pergunta em vetor e achar os k chunks mais próximos num índice. Compara a busca exata com a aproximada (HNSW) em números reais, mostra o que o k muda no resultado e por que um modelo de embedding diferente na pergunta quebra a busca sem dar erro. |
| Busca híbrida (BM25) | R2 | a fazer | — |
| Citações | R2 | a fazer | — |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

Os dois primeiros conceitos do módulo são as duas pontas do mesmo índice. O [Chunking](chunking/README.md) prepara a entrada: decide o que vira vetor, como cada pedaço de documento é cortado e que contexto ele leva na frente, tudo a partir dos [embeddings](../01-fundamentos/embeddings/README.md) do módulo anterior. A [Busca vetorial](busca-vetorial/README.md) usa esse índice na hora da pergunta: converte a pergunta em vetor com o mesmo modelo, escolhe entre a busca exata e uma aproximada como o HNSW e entrega os `k` chunks mais próximos ao prompt. Os erros de um aparecem no outro (o chunk sem contexto que a busca confunde, o `k = 1` que perde o chunk certo por poucos centésimos), e por isso os dois são medidos com as mesmas 12 perguntas. Os cards seguintes ampliam essa base: o banco de vetores guarda e filtra o índice, o reranking reordena os resultados e a busca híbrida soma a busca por palavras.
