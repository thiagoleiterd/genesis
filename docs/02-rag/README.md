# 02 · RAG

Como dar ao modelo dados que ele não conhece: dividir documentos, indexar vetores, buscar, reordenar e citar a fonte da resposta.

![Mapa do módulo RAG](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Chunking](chunking/README.md) | R1 | verificado | Como dividir documentos longos em pedaços (chunks) antes de gerar os embeddings. Mostra por que pedaços sem contexto se confundem entre si, por que os cortes por tamanho fixo quebram respostas ao meio e como um prefixo de contexto devolve ao pedaço o que a divisão tirou. |
| [Vector database](vector-database/README.md) | R2 | verificado | O que um banco de vetores acrescenta a um índice na memória: guarda cada chunk como ponto (id, vetor e metadados), grava em disco, atualiza e apaga por id ou por filtro e filtra a busca pelos metadados. Mostra em 15 consultas o que muda filtrar antes ou depois da busca e por que trocar só o texto de um chunk, sem recalcular o vetor, deixa o ponto desatualizado. |
| [Reranking](reranking/README.md) | R2 | verificado | Como reordenar os candidatos da busca vetorial com um reranker, que lê pergunta e chunk juntos, para que só os melhores cheguem ao prompt. Mostra em dados sintéticos o que o número de candidatos muda, por que o chunk certo fora da lista não tem conserto e o que custa pontuar um par por candidato. |
| [RAG multimodal](rag-multimodal/README.md) | R3 | verificado | Como colocar figuras (e áudio) no mesmo índice de busca de um RAG: transformar a figura em texto (OCR e legenda) ou indexá-la por um embedding multimodal num espaço compartilhado com o texto. Mostra num manual sintético quando só a figura responde, o que a legenda deixa de fora, o que o OCR acerta e o que a imagem custa em tokens e armazenamento. |
| [Busca vetorial](busca-vetorial/README.md) | R1 | verificado | Como transformar a pergunta em vetor e achar os k chunks mais próximos num índice. Compara a busca exata com a aproximada (HNSW) em números reais, mostra o que o k muda no resultado e por que um modelo de embedding diferente na pergunta quebra a busca sem dar erro. |
| [Busca híbrida (BM25)](busca-hibrida-bm25/README.md) | R2 | verificado | Como combinar a busca por palavras (BM25) com a busca vetorial: o BM25 acerta códigos de erro e nomes de produto, a vetorial acerta as perguntas reescritas, e a fusão junta os dois rankings. Mostra em dados sintéticos onde cada uma erra, o que a fusão RRF e a combinação linear mudam e por que a escrita diferente de um código zera o casamento. |
| [Citações](citacoes/README.md) | R2 | verificado | Como fazer a resposta de um RAG apontar para o chunk e o trecho que a sustentam, e como conferir isso por programa. Mostra em dados sintéticos quatro jeitos de uma citação falhar (ponteiro inexistente, trecho inventado, chunk errado, trecho que existe mas não sustenta), o que a conferência automática não enxerga e por que apontar por posição quebra quando o chunk muda. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

Os três primeiros conceitos do módulo cuidam do mesmo índice. O [Chunking](chunking/README.md) prepara a entrada: decide o que vira vetor, como cada pedaço de documento é cortado e que contexto ele leva na frente, tudo a partir dos [embeddings](../01-fundamentos/embeddings/README.md) do módulo anterior. A [Busca vetorial](busca-vetorial/README.md) usa esse índice na hora da pergunta: converte a pergunta em vetor com o mesmo modelo, escolhe entre a busca exata e uma aproximada como o HNSW e entrega os `k` chunks mais próximos ao prompt. Os erros de um aparecem no outro (o chunk sem contexto que a busca confunde, o `k = 1` que perde o chunk certo por poucos centésimos). O [Vector database](vector-database/README.md) é onde esse índice mora em produção: guarda cada chunk como ponto com seus metadados, grava em disco, deixa trocar ou apagar um chunk por id ou por filtro e permite que a busca respeite uma condição como o plano do cliente, filtrando antes e não depois dela.

O [Reranking](reranking/README.md) entra depois da busca e resolve o que ela deixa em aberto: quando o chunk certo veio, mas em segundo ou terceiro lugar, um reranker lê a pergunta junto com cada candidato e reordena, para que só os melhores `k` cheguem ao prompt. Ele depende da busca e do banco de vetores: o recall e o `k` da busca definem quantos candidatos entram, e o banco precisa devolver o texto dos chunks para que o reranker possa lê-los.

A [Busca híbrida (BM25)](busca-hibrida-bm25/README.md) amplia a busca vetorial: roda também uma busca por palavras (o BM25), que acerta códigos de erro e nomes de produto que o vetor deixa escapar, e funde os dois rankings (por RRF ou combinação linear) numa só lista, com o custo de manter dois índices e de decidir como pesar cada lado.

As [Citações](citacoes/README.md) fecham o caminho da resposta: depois que a busca e o reranking escolhem os chunks, cada afirmação aponta para o chunk (e o trecho) que a sustenta, e um programa confere se o ponteiro existe, se o trecho está lá e se ele sustenta a frase. Elas dependem do [Chunking](chunking/README.md), porque o tamanho do chunk define o que dá para citar e porque mudar o chunk depois (um prefixo de contexto, uma reindexação) quebra ponteiros por posição, e do card de [alucinação](../01-fundamentos/alucinacao/README.md), do módulo anterior, de onde vêm a ancoragem e a conferência do trecho citado.

O [RAG multimodal](rag-multimodal/README.md) amplia a entrada desse mesmo índice para o que não é texto: figuras, tabelas e, por transcrição, áudio. Ele depende do [Chunking](chunking/README.md) (o que vira um item do índice: um chunk, uma figura, uma página) e dos [embeddings](../01-fundamentos/embeddings/README.md), e tem duas rotas: transformar a figura em texto (OCR e legenda), que mantém o índice só de texto, ou indexá-la por um embedding multimodal num espaço compartilhado com o texto, que a deixa ser achada por uma pergunta em texto sem passar por legenda. O custo da segunda rota aparece depois da busca, no prompt, onde a imagem entra como tokens visuais, e no armazenamento. A busca continua sendo a da [Busca vetorial](busca-vetorial/README.md), e as duas rotas podem ser fundidas como na [Busca híbrida (BM25)](busca-hibrida-bm25/README.md).

Os cards seguintes ampliam essa base.
