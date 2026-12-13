---
status: verificado
etapas_criticas: [documento, chunks, embedding, índice, consulta, contexto]
resumo_modulo: "Como dividir documentos longos em pedaços (chunks) antes de gerar os embeddings. Mostra por que pedaços sem contexto se confundem entre si, por que os cortes por tamanho fixo quebram respostas ao meio e como um prefixo de contexto devolve ao pedaço o que a divisão tirou."
revisar_em: 2027-06-10
---

# Chunking

## Definição

**Chunking** é o processo de quebrar um texto grande em segmentos menores, chamados de **chunk** (pedaço). [[1]](https://www.pinecone.io/learn/chunking-strategies/) Cada chunk vira o seu próprio [embedding](../../01-fundamentos/embeddings/README.md) e entra no índice de busca, no lugar do documento inteiro. É a etapa de preparação do **RAG** (*retrieval-augmented generation*, geração aumentada por recuperação), método que busca informação relevante numa base de conhecimento e a anexa ao prompt do usuário. [[2]](https://www.anthropic.com/research/contextual-retrieval)

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), agora tem uma central de ajuda com três documentos de política, um por plano: Premium, Básico e Empresarial. Cada um tem cinco seções (como assinar, cancelamento, reembolso, cobrança e suporte) e cerca de 220 [tokens](../../01-fundamentos/tokens/README.md) (232, 215 e 224, contados com o tokenizador do modelo). As seções dos três planos dizem quase a mesma coisa com números diferentes: o reembolso do Premium sai em até 7 dias úteis, o do Básico em até 14 e o do Empresarial em até 30. Ela escreve 12 perguntas de cliente, uma por plano e por assunto (por exemplo, "em quantos dias recebo o reembolso do Premium?"), e mede se o primeiro resultado da busca é um trecho do plano certo que contém a resposta.

O experimento foi executado em 2026-12-12 na CPU, com Python 3.12.3, `sentence-transformers` 6.3.0 e o modelo de embedding `bge-m3` (1024 dimensões, aceita textos longos, então nenhum documento é cortado pelo limite de entrada). Cada estratégia de chunking gera um índice diferente; as perguntas e o modelo são sempre os mesmos. O código da melhor estratégia é curto: um chunk por seção, com o título do plano na frente do texto que vai para o embedding.

```python
chunks = []
for plano, secoes in documentos.items():
    for titulo, texto in secoes.items():
        chunks.append(
            {
                'indexado': f'Plano {plano} > {titulo}\n{texto}',  # o que vira vetor
                'devolvido': f'{titulo}\n{texto}',  # o que vai para o prompt
            }
        )
vetores = modelo.encode([c['indexado'] for c in chunks], normalize_embeddings=True)
```

Os resultados, com os três primeiros colocados contados à parte do primeiro:

| Estratégia | Chunks | Tamanho médio (tokens) | Certo em 1º | Certo entre os 3 primeiros | Tokens devolvidos no 1º lugar |
| --- | --- | --- | --- | --- | --- |
| Documento inteiro | 3 | 224 | 12 de 12 | 12 de 12 | 224 |
| Tamanho fixo, 32 tokens | 22 | 31 | 4 de 12 | 8 de 12 | 32 |
| Tamanho fixo, 64 tokens | 12 | 56 | 3 de 12 | 7 de 12 | 58 |
| Tamanho fixo, 128 tokens | 6 | 112 | 7 de 12 | 11 de 12 | 122 |
| Tamanho fixo, 64 tokens, sobreposição de 16 | 15 | 58 | 2 de 12 | 12 de 12 | 64 |
| Uma seção por chunk | 15 | 44 | 3 de 12 | 11 de 12 | 45 |
| Uma seção por chunk, com o título do plano na frente | 15 | 44 | 9 de 12 | 12 de 12 | 44 |

O documento inteiro acertou tudo, o que parece dizer que dividir só atrapalha, mas ele devolve 224 tokens para responder algo que cabe em uma frase. Dividir piorou o resultado em primeiro lugar em quase todas as estratégias, com a exceção da última. Marina fica com três perguntas: por que o documento inteiro ganhou, por que cada divisão perdeu o plano certo e o que o título na frente do chunk conserta.

## Como Funciona na Prática

Dividir tem dois motivos. Todo modelo de embedding tem um limite de entrada, e o excesso de tokens é cortado antes de virar vetor, o que pode jogar fora justamente o trecho que importava. [[3]](https://www.pinecone.io/learn/chunking-strategies/) (Foi o que o card de [embeddings](../../01-fundamentos/embeddings/README.md) mostrou com um texto de 171 tokens num modelo de limite 128.) E o chunk precisa conter a informação que a busca procura. O paper que apresentou o RAG dividiu a Wikipedia inteira em chunks disjuntos de 100 palavras, 21 milhões de documentos no total, [[4]](https://arxiv.org/html/2005.11401) e a Anthropic descreve o primeiro passo do RAG como dividir a base em pedaços que, em geral, têm no máximo algumas centenas de tokens. [[5]](https://www.anthropic.com/research/contextual-retrieval)

O resultado de Marina para o documento inteiro tem uma explicação provável, que este teste não verificou: as perguntas citam o nome do plano, e o título do documento também, então escolher o documento certo entre três é fácil. A Pinecone avisa que documentos pequenos podem nem precisar de chunking, [[6]](https://www.pinecone.io/learn/chunking-strategies/) e a Anthropic lembra que uma base de menos de 200 mil tokens pode ir inteira no prompt, sem RAG. [[7]](https://www.anthropic.com/research/contextual-retrieval) Com três documentos, Marina estaria nesse caso. O que muda é o custo: o documento inteiro entrega 224 tokens ao modelo de linguagem em cada pergunta, contra 44 de uma seção, e o vetor de um texto grande precisa resumir tudo o que há nele, o que, segundo a Pinecone, pode diluir a importância de frases individuais. [[8]](https://www.pinecone.io/learn/chunking-strategies/) Nos números de Marina, a similaridade média entre a pergunta e o trecho certo foi 0,674 no documento inteiro e 0,706 na seção com título, uma diferença pequena, que só vale como indício.

A primeira estratégia que ela tentou para dividir foi o **chunking de tamanho fixo**: cortar o texto a cada N tokens, sem olhar o conteúdo. A Pinecone recomenda começar por aí e só mudar se não bastar. [[9]](https://www.pinecone.io/learn/chunking-strategies/) A contagem de tokens precisa ser precisa, porque modelos de embedding diferentes podem tokenizar o texto de modo diferente, [[10]](https://www.pinecone.io/learn/chunking-strategies/) e por isso Marina contou com o tokenizador do próprio `bge-m3`. O resultado foi ruim: 4, 3 e 7 acertos em 12 para 32, 64 e 128 tokens. Olhando os cortes de 64 tokens, dá para ver os dois problemas. O corte cai no meio de uma frase ("o valor volta ao mesmo cartão em até 7 dias" num chunk e "úteis depois da aprovação" no seguinte), e o chunk que traz o texto do cancelamento começa em "escolha Encerrar", sem o título da seção nem o nome do plano. Uma **sobreposição** (repetir no início de um chunk os últimos tokens do chunk anterior, para que o que fica na fronteira apareça inteiro em algum deles) entra nessa conta: o tamanho do chunk, a fronteira e a sobreposição afetam a qualidade da busca, segundo a Anthropic. [[11]](https://www.anthropic.com/research/contextual-retrieval) Com 16 tokens de sobreposição, o chunk certo passou a aparecer entre os três primeiros nas 12 perguntas, mas só 2 vezes em primeiro lugar, e o índice cresceu de 12 para 15 chunks.

A alternativa foi o **chunking por estrutura**: dividir onde o próprio documento já divide (seções, parágrafos, títulos), o que a Pinecone chama de *content-aware*, estratégias que seguem a estrutura para preservar o sentido de cada chunk. [[12]](https://www.pinecone.io/learn/chunking-strategies/) Uma seção por chunk resolveu os cortes no meio da frase e deixou o chunk com o tamanho de uma resposta (44 tokens), mas o resultado em primeiro lugar foi só 3 de 12. O motivo está nos erros: o chunk certo estava entre os três primeiros em 11 das 12 perguntas, mas na frente dele aparecia a mesma seção de outro plano. "Reembolso: o valor volta ao mesmo cartão em até 14 dias" não diz de qual plano está falando, e os três reembolsos se parecem. É o mesmo problema que a Anthropic descreve com um exemplo de balanço financeiro: um chunk que diz que a receita cresceu 3% no trimestre não informa de qual empresa nem de qual período. [[13]](https://www.anthropic.com/research/contextual-retrieval)

A correção é dar de volta ao chunk o que a divisão tirou. A Anthropic chama a técnica de Contextual Retrieval e a descreve como colocar na frente de cada chunk um contexto explicativo próprio dele antes de gerar o embedding. [[14]](https://www.anthropic.com/research/contextual-retrieval) Na versão dela, um modelo de linguagem lê o documento e o chunk e escreve o contexto, geralmente com 50 a 100 tokens. [[15]](https://www.anthropic.com/research/contextual-retrieval) Marina usou uma versão manual e muito mais simples desse **prefixo de contexto**: o texto que vira vetor é "Plano Premium > Reembolso" mais o texto da seção, e o que vai para o prompt continua sendo só a seção. O resultado passou de 3 para 9 acertos em primeiro lugar em 12, com os 12 entre os três primeiros. Nos testes da própria Anthropic, o contexto reduziu em 35% a taxa de falha da recuperação entre os 20 primeiros chunks (de 5,7% para 3,7%), [[16]](https://www.anthropic.com/research/contextual-retrieval) em 49% combinado com a busca por palavras BM25, que também recebeu o contexto (de 5,7% para 2,9%) [[17]](https://www.anthropic.com/research/contextual-retrieval) e em 67% quando se acrescenta um reranker (de 5,7% para 1,9%). [[18]](https://www.anthropic.com/research/contextual-retrieval) São números de um fornecedor, medidos nos conjuntos de dados dele, e valem como ordem de grandeza.

Faltaram três acertos em primeiro lugar, e os três são as perguntas sobre o dia da cobrança. Em todas, o primeiro colocado foi a seção "Como assinar" do plano certo (que fala do preço e da renovação a cada 30 dias), e a seção de cobrança ficou em segundo. Uma explicação plausível, não testada aqui, é que "que dia é cobrado" soa parecido com preço e renovação. A busca trouxe o chunk errado, mas o certo estava ao lado, e há duas saídas conhecidas: a **expansão de chunks**, que traz para cada resultado os chunks vizinhos dentro de uma janela, [[19]](https://www.pinecone.io/learn/chunking-strategies/) e o reranking, assunto do card de reranking. Para saber qual tamanho de chunk usar, a Pinecone sugere testar uma faixa, por exemplo 128 ou 256 tokens contra 512 ou 1024, com perguntas representativas do uso real e comparar os resultados. [[20]](https://www.pinecone.io/learn/chunking-strategies/) Foi o que Marina fez, com a diferença de que doze perguntas são poucas.

## Diagrama

![Como o chunking funciona: o documento é dividido em chunks, cada chunk recebe um prefixo de contexto, vira um embedding e entra no índice de vetores, onde a consulta busca o chunk mais próximo; sem o contexto os chunks parecidos se confundem e o corte por tamanho fixo quebra a resposta](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue o caminho de um documento de Marina até a resposta da busca:

- *Documento:* cada política de plano, com cerca de 220 tokens e cinco seções.
- *Chunks:* os pedaços em que o documento é dividido (no exemplo, uma seção por chunk); o corte por tamanho fixo é o risco da caixa vermelha logo abaixo, porque pode partir a resposta ao meio.
- *Prefixo de contexto:* o título do plano (e da seção) colocado na frente do chunk só para gerar o vetor; sem ele, as seções parecidas de planos diferentes se confundem (caixa vermelha abaixo).
- *Embedding:* o vetor de cada chunk, gerado a partir do texto com o prefixo.
- *Índice de vetores:* onde os vetores ficam guardados, um por chunk.
- *Consulta:* a pergunta do cliente, que vira vetor e é comparada com o índice.
- *Chunk devolvido:* o chunk mais próximo, que vai para o prompt sem o prefixo.

## Trade-offs e Armadilhas Comuns

Cinco cuidados valem anotação para a central de ajuda de Marina.

- Chunking só vale quando os documentos são longos ou o conjunto é grande. Com três documentos de 220 tokens, o documento inteiro acertou 12 de 12, e o custo foi mandar 224 tokens por pergunta. Pergunte primeiro se o conjunto cabe no prompt ou no limite do modelo.
- Cortar por tamanho quebra respostas ao meio e separa o título do texto. O ganho é a simplicidade, e a Pinecone recomenda começar por aí. A conta de Marina diz para medir antes de ficar: 2 a 7 acertos em 12, contra 9 com seção e título.
- Chunk sem contexto se confunde com os parecidos. Seções iguais de planos diferentes só se distinguem pelo título, então o título (ou um resumo do documento) precisa entrar no texto que vira vetor. O custo da versão com modelo de linguagem é uma chamada por chunk, que a Anthropic estimou em US$ 1,02 por milhão de tokens de documento, com cache de prompt e os tamanhos que ela assumiu (chunks de 800 tokens, documentos de 8 mil). O número vem de um post de setembro de 2024, com o modelo e os preços da época, e pode ter mudado. [[21]](https://www.anthropic.com/research/contextual-retrieval) Se o documento mudar, é preciso gerar de novo.
- Mudar a estratégia de chunking obriga a recalcular todos os vetores. Chunks menores também significam mais vetores para guardar: de 3 documentos saíram 15 chunks, e com sobreposição o índice cresce (12 para 15 na conta de Marina). Cada vetor de 1024 dimensões em 32 bits ocupa 4.096 bytes, como no card de [embeddings](../../01-fundamentos/embeddings/README.md).
- Não existe tamanho que sirva para tudo. [[22]](https://www.pinecone.io/learn/chunking-strategies/) Doze perguntas em três documentos são uma anedota, não um benchmark: antes de decidir, monte um conjunto de perguntas com a resposta certa marcada, que é assunto do card de golden set, e compare as estratégias nele.

## Termos Novos

- **Chunking** — processo de dividir um texto grande em segmentos menores antes de gerar os embeddings.
- **Chunk** — cada pedaço resultante da divisão de um texto, que vira o seu próprio vetor no índice.
- **RAG** — *retrieval-augmented generation*: método que busca informação relevante numa base de conhecimento e a anexa ao prompt do usuário.
- **Chunking de tamanho fixo** — divisão do texto a cada N tokens, sem olhar o conteúdo.
- **Sobreposição** — repetição, no início de um chunk, dos últimos tokens do chunk anterior, para que o que fica na fronteira apareça inteiro em algum deles.
- **Chunking por estrutura** — divisão do texto onde o próprio documento já divide (seções, parágrafos, títulos).
- **Prefixo de contexto** — texto que identifica de onde o chunk vem (documento, seção), colocado na frente do chunk só no momento de gerar o embedding.
- **Expansão de chunks** — pós-processamento que, para cada chunk encontrado, traz também os vizinhos dentro de uma janela.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina precisa decidir como indexar os três documentos de política. O documento inteiro acertou 12 de 12 em primeiro lugar e a seção com título acertou 9 de 12. Qual estratégia ela deve escolher hoje, o que muda se a base crescer e qual o custo de cada uma?

   *Resposta:* Hoje ela pode ficar com o documento inteiro: são três documentos de cerca de 220 tokens, a Pinecone avisa que documentos pequenos podem nem precisar de chunking [[6]](https://www.pinecone.io/learn/chunking-strategies/) e uma base de menos de 200 mil tokens pode ir inteira no prompt. [[7]](https://www.anthropic.com/research/contextual-retrieval) O custo é entregar 224 tokens ao modelo a cada pergunta, contra 44 de uma seção, e o vetor de um texto grande pode diluir frases individuais. [[8]](https://www.pinecone.io/learn/chunking-strategies/) O 12 de 12 provavelmente se deve a perguntas e títulos que citam o nome do plano, o que o teste não verificou. Se a base crescer, a escolha passa a ser uma seção por chunk com o título na frente do texto que vira vetor: 9 de 12 em primeiro lugar, 12 de 12 entre os três primeiros e só 44 tokens devolvidos, ao custo de mais vetores (15 em vez de 3), do título a manter e do recálculo de todos os vetores se a estratégia mudar. Os três erros restantes (as perguntas sobre o dia da cobrança) pedem expansão de chunks ou reranking.

2. *Pergunta (falha ou armadilha):* Um colega divide os documentos em chunks de 64 tokens, sem olhar a estrutura, e a busca passa a trazer a seção certa do plano errado e respostas cortadas no meio. O que está acontecendo, por que a sobreposição de 16 tokens não melhorou o primeiro lugar e como corrigir?

   *Resposta:* O corte por tamanho fixo ignora a estrutura: parte frases ("o valor volta ao mesmo cartão em até 7 dias" num chunk e "úteis depois da aprovação" no seguinte) e deixa chunks sem o título da seção e sem o nome do plano. Como as seções dos três planos dizem quase o mesmo com números diferentes, o chunk sem contexto se confunde com os parecidos; foi 3 acertos em 12 em primeiro lugar e 7 entre os três primeiros. A sobreposição repete o fim do chunk anterior no início do seguinte e fez o chunk certo aparecer entre os três primeiros nas 12 perguntas, mas só 2 vezes em primeiro, e o índice cresceu de 12 para 15 chunks: ela cobre a fronteira, não diz de qual plano o chunk fala. A correção é dividir pela estrutura, uma seção por chunk, e colocar o título do plano e da seção na frente do texto que vira vetor, deixando no prompt só a seção. É uma versão simples da técnica que a Anthropic chama de Contextual Retrieval, em que um modelo escreve o contexto de cada chunk. [[14]](https://www.anthropic.com/research/contextual-retrieval)

3. *Pergunta (número, limite ou caso novo):* O índice por seção com título tem 15 chunks de 1024 dimensões em ponto flutuante de 32 bits. Quantos bytes de vetores isso ocupa? A estratégia de 64 tokens gerou 12 chunks sem sobreposição e 15 com sobreposição de 16 tokens: quanto o índice cresce? E que custos extras entram ao trocar o título escrito à mão por um prefixo gerado por um modelo de linguagem?

   *Resposta:* Cada vetor de 1024 dimensões em 32 bits ocupa 4.096 bytes, então 15 chunks ocupam 61.440 bytes (15 × 4.096). Com a sobreposição, o índice de 64 tokens passa de 12 para 15 chunks, um crescimento de 25% (3 vetores, cerca de 12 mil bytes a mais). Trocar o título manual por um contexto gerado por modelo acrescenta uma chamada ao modelo por chunk, com 50 a 100 tokens de contexto geralmente, [[15]](https://www.anthropic.com/research/contextual-retrieval) e é preciso gerar de novo se o documento mudar. A Anthropic estimou US$ 1,02 por milhão de tokens de documento, com cache de prompt e chunks de 800 tokens em documentos de 8 mil, mas é um número de um post de setembro de 2024 que pode ter mudado. [[21]](https://www.anthropic.com/research/contextual-retrieval)

## Referências

1. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção What is chunking?. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
2. Anthropic. *Introducing Contextual Retrieval*, introdução (definição de RAG). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
3. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Why do we need chunking for our applications?. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
4. Lewis, P. et al. *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*, seção 3 (Experiments). https://arxiv.org/html/2005.11401 (acesso em 2026-12-12).
5. Anthropic. *Introducing Contextual Retrieval*, seção A primer on RAG. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
6. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção What should we think about when choosing a chunking strategy?. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
7. Anthropic. *Introducing Contextual Retrieval*, seção A note on simply using a longer prompt. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
8. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Embedding short and long content. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
9. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Chunking methods, Fixed-size chunking. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
10. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Chunking methods, Fixed-size chunking (tokenização). https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
11. Anthropic. *Introducing Contextual Retrieval*, seção Implementation considerations, Chunk boundaries. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
12. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Chunking methods, Content-aware chunking. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
13. Anthropic. *Introducing Contextual Retrieval*, seção The context conundrum in traditional RAG. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
14. Anthropic. *Introducing Contextual Retrieval*, seção Introducing Contextual Retrieval. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
15. Anthropic. *Introducing Contextual Retrieval*, seção Implementing Contextual Retrieval. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
16. Anthropic. *Introducing Contextual Retrieval*, seção Performance improvements (Contextual Embeddings). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
17. Anthropic. *Introducing Contextual Retrieval*, seção Performance improvements (Contextual Embeddings e BM25). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
18. Anthropic. *Introducing Contextual Retrieval*, seção Further boosting performance with Reranking. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
19. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Post-processing chunks with chunk expansion. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
20. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Figuring out the best chunking strategy (Selecting a Range of Chunk Sizes). https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
21. Anthropic. *Introducing Contextual Retrieval*, seção Using Prompt Caching to reduce the costs of Contextual Retrieval. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-12).
22. Schwaber-Cohen, R.; Patel, A. (Pinecone). *Chunking Strategies for LLM Applications*, seção Wrapping up. https://www.pinecone.io/learn/chunking-strategies/ (acesso em 2026-12-12).
