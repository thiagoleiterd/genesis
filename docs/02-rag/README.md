# 02 · RAG

Como dar ao modelo dados que ele não conhece: dividir documentos, indexar vetores, buscar, reordenar e citar a fonte da resposta.

![Mapa do módulo RAG](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Chunking](chunking/README.md) | R1 | verificado | Como dividir documentos longos em pedaços (chunks) antes de gerar os embeddings. Mostra por que pedaços sem contexto se confundem entre si, por que os cortes por tamanho fixo quebram respostas ao meio e como um prefixo de contexto devolve ao pedaço o que a divisão tirou. |
| [Vector database](vector-database/README.md) | R2 | verificado | O que um banco de vetores acrescenta a um índice na memória: guarda cada chunk como ponto (id, vetor e metadados), grava em disco, atualiza e apaga por id ou por filtro e filtra a busca pelos metadados. Mostra em 15 consultas o que muda filtrar antes ou depois da busca e por que trocar só o texto de um chunk, sem recalcular o vetor, deixa o ponto desatualizado. |
| Reranking | R2 | a fazer | — |
| RAG multimodal | R3 | a fazer | — |
| [Busca vetorial](busca-vetorial/README.md) | R1 | verificado | Como transformar a pergunta em vetor e achar os k chunks mais próximos num índice. Compara a busca exata com a aproximada (HNSW) em números reais, mostra o que o k muda no resultado e por que um modelo de embedding diferente na pergunta quebra a busca sem dar erro. |
| Busca híbrida (BM25) | R2 | a fazer | — |
| Citações | R2 | a fazer | — |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

Os três primeiros conceitos do módulo cuidam do mesmo índice. O [Chunking](chunking/README.md) prepara a entrada: decide o que vira vetor, como cada pedaço de documento é cortado e que contexto ele leva na frente, tudo a partir dos [embeddings](../01-fundamentos/embeddings/README.md) do módulo anterior. A [Busca vetorial](busca-vetorial/README.md) usa esse índice na hora da pergunta: converte a pergunta em vetor com o mesmo modelo, escolhe entre a busca exata e uma aproximada como o HNSW e entrega os `k` chunks mais próximos ao prompt. Os erros de um aparecem no outro (o chunk sem contexto que a busca confunde, o `k = 1` que perde o chunk certo por poucos centésimos). O [Vector database](vector-database/README.md) é onde esse índice mora em produção: guarda cada chunk como ponto com seus metadados, grava em disco, deixa trocar ou apagar um chunk por id ou por filtro e permite que a busca respeite uma condição como o plano do cliente, filtrando antes e não depois dela. Os cards seguintes ampliam essa base: o reranking reordena os resultados e a busca híbrida soma a busca por palavras.
