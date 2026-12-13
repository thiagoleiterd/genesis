---
status: verificado
etapas_criticas: [pergunta, embedding da pergunta, índice de vetores, k vizinhos, chunks, prompt]
resumo_modulo: "Como transformar a pergunta em vetor e achar os k chunks mais próximos num índice. Compara a busca exata com a aproximada (HNSW) em números reais, mostra o que o k muda no resultado e por que um modelo de embedding diferente na pergunta quebra a busca sem dar erro."
revisar_em: 2027-06-11
---

# Busca vetorial

## Definição

**Busca vetorial** é a etapa que recebe a pergunta já convertida em [embedding](../../01-fundamentos/embeddings/README.md) e devolve, de um **índice de vetores** (o armazém dos vetores de todos os chunks, cada um guardado com um identificador que leva de volta ao texto), os que estão mais perto dela. [[1]](https://www.pinecone.io/learn/vector-search-basics/) Os **vizinhos mais próximos** são esses vetores vizinhos da pergunta, e o número deles é o parâmetro `k` (chamado de `top_k` em vários serviços): pedir `k = 3` é pedir os três mais próximos, como um `LIMIT 3` de SQL. [[2]](https://www.pinecone.io/learn/vector-search-basics/) Os [chunks](../chunking/README.md) correspondentes são o que o RAG coloca no prompt.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), já tem o índice do [chunking](../chunking/README.md): 15 chunks, um por seção das políticas dos três planos, com o título do plano na frente do texto que vira vetor, 1024 números por vetor (modelo `bge-m3`). Falta a parte que responde ao cliente. A pergunta passa pelo mesmo modelo, vira um vetor, e uma linha de código compara esse vetor com os 15 e devolve os `k` melhores.

```python
consulta = modelo.encode(['que dia é cobrado o plano Premium?'], normalize_embeddings=True)[0]
pontuacoes = vetores @ consulta  # 15 produtos escalares, que aqui são cossenos
vizinhos = np.argsort(-pontuacoes)[:k]  # índices dos k maiores
```

Executado em 2026-12-13 na CPU (Python 3.11.15, `sentence-transformers` 6.3.0, `numpy` 2.4.6), o ranking dessa pergunta foi este:

| Posição | Pontuação | Chunk | É o que responde? |
| --- | --- | --- | --- |
| 1 | 0,7005 | Plano Premium > Como assinar | não |
| 2 | 0,6968 | Plano Premium > Cobrança | sim |
| 3 | 0,6378 | Plano Premium > Suporte | não |
| 4 | 0,6078 | Plano Premium > Cancelamento | não |
| 5 | 0,6058 | Plano Básico > Cobrança | não |

O pior dos 15 pontuou 0,4202 (Plano Empresarial > Cancelamento). Com as 12 perguntas do card anterior, o chunk certo ficou em primeiro lugar em 9 delas com `k = 1`, e entre os `k` primeiros em 12 de 12 com `k = 2`, `k = 3` e `k = 5`. A conta inteira levou 0,017 ms por pergunta. Isso deixa Marina com três dúvidas: o que escolher para `k`, o que acontece quando a loja deixar de ter 15 chunks e ter 75 mil, e o que quebra se a pergunta for convertida em vetor por um modelo diferente do que montou o índice.

## Como Funciona na Prática

O caminho é curto. A pergunta vira vetor, o vetor é comparado com os do índice, os `k` mais próximos viram uma lista de identificadores e cada identificador leva ao texto do chunk, que entra no prompt. O serviço da Pinecone devolve, além dos identificadores, uma pontuação para cada resultado. [[3]](https://www.pinecone.io/learn/vector-search-basics/) A de Marina é a [similaridade de cosseno](../../01-fundamentos/embeddings/README.md), e a tabela mostra por que a pontuação sozinha não decide: o chunk certo (0,6968) ficou 0,0037 abaixo de "Como assinar" (0,7005), e na outra pergunta o certo pontuou 0,7683. A pontuação ordena os candidatos de uma mesma consulta, e não mede se a resposta está lá.

A busca que Marina fez compara a pergunta com todos os vetores do índice e devolve os `k` mais próximos, a **busca exata**: ela sempre acha os vizinhos verdadeiros, ao custo de olhar cada vetor. [[4]](https://www.pinecone.io/learn/series/faiss/vector-indexes/) A Pinecone resume o preço dessa garantia como qualidade de busca perfeita em troca de velocidade baixa, [[5]](https://www.pinecone.io/learn/series/faiss/vector-indexes/) e observa que a velocidade pode ser irrelevante em bases pequenas. [[6]](https://www.pinecone.io/learn/series/faiss/vector-indexes/) Com 15 vetores, 0,017 ms é irrelevante.

O `k` é a primeira decisão. Com `k = 1`, os três erros de Marina (as perguntas sobre o dia da cobrança, em que "Como assinar" ganhou por pouco) acontecem. Com `k = 2`, o chunk certo aparece nas 12 perguntas, ao custo de entregar ao modelo dois chunks em vez de um: cerca de 88 tokens, já que o chunk médio tem 44. Aumentar além disso não ganhou nada neste teste (12 de 12 também com 3 e 5), mas custa mais tokens e deixa mais ruído no prompt. O `k` correto é o menor que ainda traz a resposta nos casos de teste, e quem mede isso é o conjunto de perguntas com resposta marcada de um card futuro, o golden set.

A segunda dúvida é o que a busca exata faz quando a base cresce. Marina não tem 75 mil chunks, então o teste usou um substituto declarado: 75.215 passagens distintas da Wikipedia em inglês do conjunto `natural-questions`, com vetores de 384 números do modelo `all-MiniLM-L6-v2`, e 300 perguntas reais do mesmo conjunto (uma passagem certa marcada para cada uma). O índice exato do FAISS (*Facebook AI Similarity Search*, uma das bibliotecas de índices de vetores) [[7]](https://www.pinecone.io/learn/series/faiss/vector-indexes/), numa só linha de execução na CPU, levou 0,542 ms por pergunta com 10 mil passagens, 1,965 ms com 30 mil e 5,105 ms com as 75.215. Foram 7,5 vezes mais vetores e 9,4 vezes mais tempo: a busca exata cresce na proporção do tamanho da base. Cinco milissegundos ainda parecem pouco (e 0,5 ms com 10 mil passagens, menos ainda), mas é uma pergunta por vez, em uma base que cabe numa máquina, e a Pinecone afirma que a busca por similaridade atende bases com mais de um bilhão de itens em menos de um segundo. [[8]](https://www.pinecone.io/learn/series/faiss/vector-indexes/)

Para ganhar velocidade, a Pinecone aponta dois caminhos: reduzir o tamanho dos vetores ou reduzir o escopo da busca, olhando só parte dos vetores. Qualquer um deles deixa de ser uma busca exaustiva e vira uma **busca aproximada** (*approximate nearest neighbors*, ANN), que não olha todos os vetores e por isso pode deixar de devolver algum dos vizinhos verdadeiros. [[9]](https://www.pinecone.io/learn/series/faiss/vector-indexes/) É uma troca declarada: sempre há uma compensação entre velocidade e qualidade da busca. [[10]](https://www.pinecone.io/learn/series/faiss/vector-indexes/)

Um dos índices aproximados mais populares é o **HNSW** (*Hierarchical Navigable Small World*, "mundo pequeno navegável hierárquico"), um grafo em que cada vetor se liga a alguns vizinhos e que aparece entre os de melhor desempenho para busca por similaridade. [[11]](https://www.pinecone.io/learn/series/faiss/hnsw/) A ideia lembra um mapa em escalas. O grafo tem várias camadas: nas de cima ficam poucos vetores e ligações longas, para atravessar a base em poucos saltos, e nas de baixo ficam todos os vetores e ligações curtas, para acertar o destino. [[12]](https://www.pinecone.io/learn/series/faiss/hnsw/) O vetor entra na camada mais alta sorteada com uma probabilidade que decai exponencialmente, e por isso cada camada tem muito menos vetores do que a de baixo. [[13]](https://arxiv.org/abs/1603.09320) A busca entra pelo topo, anda a cada passo para o vizinho mais perto da pergunta até que nenhum vizinho esteja mais perto, desce uma camada e repete até a de baixo. [[14]](https://www.pinecone.io/learn/series/faiss/hnsw/) Os autores do HNSW afirmam que a busca escala de forma logarítmica, [[15]](https://arxiv.org/abs/1603.09320) em vez de linear: dobrar a base não dobra o tempo.

No teste de Marina, o HNSW do FAISS ficou assim, com `M = 16` (o número de vizinhos que cada vetor ganha ao entrar no grafo [[16]](https://www.pinecone.io/learn/series/faiss/hnsw/)), construído com `efConstruction = 200` e consultado com `efSearch = 50`, e comparado com a busca exata sobre as mesmas perguntas:

| Passagens | Exata (ms/pergunta) | HNSW, `efSearch = 50` (ms/pergunta) | Recall@10 | Passagem certa nos 10 primeiros, exata e HNSW |
| --- | --- | --- | --- | --- |
| 10.000 | 0,542 | 0,071 | 0,980 | 0,978 e 0,978 |
| 30.000 | 1,965 | 0,116 | 0,983 | 0,985 e 0,985 |
| 75.215 | 5,105 | 0,144 | 0,981 | 0,910 e 0,900 |

O **recall** (aqui, *recall@10*) é a fração dos 10 vizinhos que a busca exata devolveria e que a aproximada também devolveu: 0,981 quer dizer que a aproximada acertou 98,1% deles. Com 75.215 passagens o HNSW foi 35 vezes mais rápido (5,105 ms contra 0,144 ms) e o tempo dobrou entre 10 mil e 75 mil passagens, contra 9,4 vezes na exata. A última coluna importa mais para quem constrói RAG: a passagem certa estava nos 10 primeiros em 91,0% das perguntas na busca exata e em 90,0% no HNSW. A perda de recall virou um ponto percentual de resposta perdida, e a própria busca exata já deixava 9% das perguntas sem a passagem certa, o que não é culpa da aproximação. Esse resultado é do modelo `all-MiniLM-L6-v2`, de textos em inglês e de uma configuração, e não vale para outro índice.

O parâmetro que troca velocidade por recall na hora da consulta é o **efSearch**: em termos simples, e esta é a explicação do doc e não um detalhe da fonte, quantos candidatos a busca mantém em jogo enquanto navega pelo grafo. A fonte confirma o efeito geral, valores maiores dão mais recall, mas o tempo de busca pode crescer de forma dramática. [[17]](https://www.pinecone.io/learn/series/faiss/hnsw/) Nos 75.215 vetores:

| `efSearch` | Tempo (ms/pergunta) | Recall@10 | Mesmo 1º lugar da exata | Passagem certa nos 10 primeiros |
| --- | --- | --- | --- | --- |
| 10 | 0,046 | 0,894 | 93,3% | 0,850 |
| 20 | 0,070 | 0,951 | 97,7% | 0,890 |
| 50 | 0,144 | 0,981 | 99,0% | 0,900 |
| 100 | 0,280 | 0,994 | 100% | 0,910 |
| 200 | 0,456 | 0,998 | 100% | 0,910 |

Com `efSearch = 10`, a busca é a mais rápida e a passagem certa some em 6 pontos percentuais a mais que na exata (0,850 contra 0,910). Com 100, o resultado final empata com o da busca exata (0,910) e a consulta é 18 vezes mais rápida (0,280 ms contra 5,105 ms). Passar de 100 para 200 só gasta tempo. Marina escolheria o menor valor que fecha a conta no conjunto de perguntas dela, e não o da tabela.

A terceira dúvida é a mais traiçoeira, porque não gera erro. O card de [embeddings](../../01-fundamentos/embeddings/README.md) avisou que vetores de modelos diferentes não se misturam, e que dimensões diferentes nem deixam a conta rodar. Se as dimensões forem iguais, a conta roda e devolve números. Marina indexou os 15 chunks com o `multilingual-e5-base` (768 números) e fez as mesmas 12 perguntas com o mesmo modelo: 12 de 12 em primeiro lugar. Depois converteu só as perguntas com o `paraphrase-multilingual-mpnet-base-v2`, que também tem 768 números: 1 de 12 em primeiro lugar, 4 de 12 entre os três primeiros e 7 de 12 entre os cinco primeiros. Nenhuma exceção, nenhum aviso, só resultados ruins.

## Diagrama

![Como a busca vetorial funciona: a pergunta do cliente vira embedding, é comparada com o índice de vetores por busca exata ou HNSW, os k vizinhos mais próximos viram os chunks que entram no prompt; os riscos são um modelo de embedding diferente na pergunta, o custo da busca exata crescer com a base, o HNSW perder recall e um k pequeno demais](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue uma pergunta de cliente da loja de Marina até o prompt:

- *Pergunta do cliente:* o texto que chega, por exemplo "que dia é cobrado o plano Premium?".
- *Embedding da pergunta:* a pergunta vira vetor, com o mesmo modelo que gerou o índice (a caixa vermelha abaixo mostra o que acontece com um modelo diferente: nenhum erro, só resultados ruins).
- *Índice de vetores:* o armazém com um vetor por chunk, com o qual a pergunta é comparada.
- *Exata ou HNSW:* a escolha de como buscar; a busca exata varre todos os vetores e seu tempo cresce com a base (caixa acima), e o HNSW pega um atalho pelo grafo e pode perder recall (caixa abaixo).
- *k vizinhos:* os `k` vetores mais próximos; com `k = 1`, os três erros de Marina aparecem (caixa abaixo).
- *Chunks no prompt:* os identificadores dos vizinhos viram o texto dos chunks, que entra no prompt do modelo.

## Trade-offs e Armadilhas Comuns

- Troque de modelo e a pergunta tem de usar o mesmo modelo do índice. O resultado de Marina com modelos diferentes e a mesma dimensão (1 de 12) mostra que a busca continua devolvendo `k` resultados com pontuações plausíveis. Guarde o nome e a versão do modelo junto do índice e trate a troca como motivo para recalcular todos os vetores.
- A busca aproximada devolve só os vizinhos muito próximos, e o recall mede quanto isso custa. No teste, `efSearch = 10` perdeu 6 pontos de passagens certas; o valor certo vem de medir no seu conjunto de perguntas, e não de um tutorial. Cada reindexação também reconstrói o grafo: 40,0 s para as 75.215 passagens, contra 2,1 s para as 10.000.
- O HNSW gasta mais memória que a busca exata: 126,4 MB contra 115,5 MB (9,4% a mais) no índice de 75.215 vetores de 384 números, e a Pinecone avisa que o HNSW não é o melhor índice em uso de memória. [[18]](https://www.pinecone.io/learn/series/faiss/hnsw/) Para a base da loja, de 15 vetores, nada disso importa e a busca exata resolve.
- Cada serviço tem limites próprios, sujeitos a mudança. A documentação do Cloudflare Vectorize (acesso em 2026-12-13) aceita até 1536 dimensões por vetor [[19]](https://developers.cloudflare.com/vectorize/platform/limits/) e 20.000.000 de vetores por índice. [[20]](https://developers.cloudflare.com/vectorize/platform/limits/) O `bge-m3` de Marina (1024) cabe; um modelo de 3072 dimensões não caberia. Confira os limites do serviço antes de escolher o modelo.
- Perto não é certo. O ranking de Marina colocou "Como assinar" na frente de "Cobrança" por 0,0037. Mais `k`, reranking e um prefixo de contexto no chunk são as saídas, e a busca vetorial sozinha não substitui nenhuma delas. A busca por palavras, que complementa a vetorial, é assunto de um card futuro.
- Marina poderia filtrar por plano antes de buscar, em vez de depender do nome na pergunta. Esse filtro é recurso do banco de vetores, que também é assunto de um card futuro.

## Termos Novos

- **Busca vetorial** — etapa que converte a pergunta em embedding e devolve os vetores mais próximos dela num índice.
- **Índice de vetores** — armazém dos vetores dos chunks, cada um guardado com um identificador que leva de volta ao texto.
- **Vizinhos mais próximos** — os vetores do índice que estão mais perto do vetor da pergunta; o número deles é o parâmetro `k`.
- **Busca exata** — busca que compara a pergunta com todos os vetores do índice e sempre devolve os vizinhos verdadeiros, ao custo de olhar cada vetor.
- **Busca aproximada** — busca (ANN, *approximate nearest neighbors*) que não olha todos os vetores e por isso pode deixar de devolver algum dos vizinhos verdadeiros.
- **HNSW** — índice aproximado em forma de grafo com várias camadas, em que a busca desce das ligações longas do topo para as curtas da base.
- **Recall** — fração dos vizinhos verdadeiros (os da busca exata) que a busca aproximada também devolveu.
- **efSearch** — parâmetro de consulta do HNSW que troca velocidade por recall: valores maiores deixam a busca mais lenta e mais próxima da exata.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Hoje o índice de Marina tem 15 chunks, mas a loja pode chegar a dezenas de milhares. Que tipo de busca ela deve usar agora e qual `k` escolher? O que muda quando a base crescer e qual o custo de mudar?

   *Resposta:* Com 15 chunks, a busca exata: ela levou 0,017 ms por pergunta e a Pinecone observa que a velocidade pode ser irrelevante em bases pequenas. [[6]](https://www.pinecone.io/learn/series/faiss/vector-indexes/) Para o `k`, o menor que ainda traz a resposta: `k = 1` acertou 9 de 12, e `k = 2` acertou as 12, ao custo de cerca de 88 tokens (o chunk médio tem 44); 3 e 5 não ganharam nada e só gastam tokens. Com a base crescendo, a busca exata cresce na proporção: 0,542 ms com 10 mil passagens, 1,965 ms com 30 mil e 5,105 ms com 75.215. A alternativa é o HNSW, que com `efSearch = 50` levou 0,144 ms nas 75.215 passagens, ao custo de recall (0,981), de reconstruir o grafo (40,0 s contra 2,1 s para 10 mil passagens) e de memória (126,4 MB contra 115,5 MB). O ponto de troca depende do tráfego e da latência aceitável, e quem decide é a medição no seu conjunto de perguntas.

2. *Pergunta (falha ou armadilha):* Um colega troca o modelo que converte as perguntas em vetor por outro que também tem 768 números, sem reindexar os chunks. Nada dá erro, mas os clientes recebem respostas piores. O que está acontecendo, por que ninguém vê um erro e o que fazer?

   *Resposta:* A pergunta e o índice passaram a vir de modelos diferentes, e vetores de modelos diferentes não se misturam, mesmo com o mesmo tamanho. Como as dimensões coincidem, a conta roda e devolve `k` resultados com pontuações plausíveis, sem exceção nem aviso. No teste de Marina, com o mesmo modelo nos dois lados o chunk certo ficou em primeiro lugar em 12 de 12 perguntas; com o modelo da pergunta trocado, em 1 de 12, e em 7 de 12 entre os cinco primeiros. A correção é usar na pergunta o mesmo modelo do índice, guardar o nome e a versão do modelo junto do índice e tratar a troca de modelo como motivo para recalcular todos os vetores dos chunks.

3. *Pergunta (número, limite ou caso novo):* Com 75.215 passagens, compare `efSearch = 10` e `efSearch = 100` (tempo, recall e passagem certa nos 10 primeiros) com a busca exata. E se Marina quisesse um modelo de 3072 dimensões no Cloudflare Vectorize, o que o doc diz?

   *Resposta:* Com `efSearch = 10`, a busca levou 0,046 ms, com recall@10 de 0,894 e passagem certa nos 10 primeiros em 0,850. Com `efSearch = 100`, 0,280 ms, recall de 0,994 e passagem certa em 0,910. A busca exata levou 5,105 ms e também ficou em 0,910: com 100 o resultado final empata com o da exata e a consulta é 18 vezes mais rápida, enquanto o 10 é o mais rápido, mas perde 6 pontos percentuais de passagem certa. Sobre o Vectorize, a documentação aceita até 1536 dimensões por vetor [[19]](https://developers.cloudflare.com/vectorize/platform/limits/) e 20.000.000 de vetores por índice, [[20]](https://developers.cloudflare.com/vectorize/platform/limits/) então o `bge-m3` (1024) cabe e um modelo de 3072 dimensões não caberia; os limites podem mudar e devem ser conferidos antes de escolher o modelo.

## Referências

1. Kogan, G. (Pinecone). *What is Vector Search?*, seção What to do with your vector embeddings (índice de vetores). https://www.pinecone.io/learn/vector-search-basics/ (acesso em 2026-12-13).
2. Kogan, G. (Pinecone). *What is Vector Search?*, seção What to do with your vector embeddings (top_k). https://www.pinecone.io/learn/vector-search-basics/ (acesso em 2026-12-13).
3. Kogan, G. (Pinecone). *What is Vector Search?*, seção What to do with your vector embeddings (pontuação). https://www.pinecone.io/learn/vector-search-basics/ (acesso em 2026-12-13).
4. Pinecone. *Nearest Neighbor Indexes for Similarity Search*, seção Flat And Accurate. https://www.pinecone.io/learn/series/faiss/vector-indexes/ (acesso em 2026-12-13).
5. Pinecone. *Nearest Neighbor Indexes for Similarity Search*, seção Flat And Accurate (qualidade perfeita). https://www.pinecone.io/learn/series/faiss/vector-indexes/ (acesso em 2026-12-13).
6. Pinecone. *Nearest Neighbor Indexes for Similarity Search*, seção Flat And Accurate, When To Use. https://www.pinecone.io/learn/series/faiss/vector-indexes/ (acesso em 2026-12-13).
7. Pinecone. *Nearest Neighbor Indexes for Similarity Search*, seção Indexes For Efficient Search. https://www.pinecone.io/learn/series/faiss/vector-indexes/ (acesso em 2026-12-13).
8. Pinecone. *Nearest Neighbor Indexes for Similarity Search*, introdução (bases com bilhões de vetores). https://www.pinecone.io/learn/series/faiss/vector-indexes/ (acesso em 2026-12-13).
9. Pinecone. *Nearest Neighbor Indexes for Similarity Search*, seção Balancing Search Time (busca aproximada). https://www.pinecone.io/learn/series/faiss/vector-indexes/ (acesso em 2026-12-13).
10. Pinecone. *Nearest Neighbor Indexes for Similarity Search*, seção Balancing Search Time (compromisso entre velocidade e qualidade). https://www.pinecone.io/learn/series/faiss/vector-indexes/ (acesso em 2026-12-13).
11. Pinecone. *Hierarchical Navigable Small Worlds (HNSW)*, parágrafo de abertura. https://www.pinecone.io/learn/series/faiss/hnsw/ (acesso em 2026-12-13).
12. Pinecone. *Hierarchical Navigable Small Worlds (HNSW)*, seção Foundations of HNSW (camadas). https://www.pinecone.io/learn/series/faiss/hnsw/ (acesso em 2026-12-13).
13. Malkov, Y. A.; Yashunin, D. A. *Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs*, resumo (camada sorteada). https://arxiv.org/abs/1603.09320 (acesso em 2026-12-13).
14. Pinecone. *Hierarchical Navigable Small Worlds (HNSW)*, seção Creating HNSW (busca camada a camada). https://www.pinecone.io/learn/series/faiss/hnsw/ (acesso em 2026-12-13).
15. Malkov, Y. A.; Yashunin, D. A. *Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs*, resumo (escala logarítmica). https://arxiv.org/abs/1603.09320 (acesso em 2026-12-13).
16. Pinecone. *Hierarchical Navigable Small Worlds (HNSW)*, seção Implementation of HNSW (parâmetro M). https://www.pinecone.io/learn/series/faiss/hnsw/ (acesso em 2026-12-13).
17. Pinecone. *Hierarchical Navigable Small Worlds (HNSW)*, seção HNSW Performance (recall e tempo de busca). https://www.pinecone.io/learn/series/faiss/hnsw/ (acesso em 2026-12-13).
18. Pinecone. *Hierarchical Navigable Small Worlds (HNSW)*, seção Improving Memory Usage and Search Speeds. https://www.pinecone.io/learn/series/faiss/hnsw/ (acesso em 2026-12-13).
19. Cloudflare. *Vectorize, Limits* (dimensões por vetor). https://developers.cloudflare.com/vectorize/platform/limits/ (acesso em 2026-12-13).
20. Cloudflare. *Vectorize, Limits* (vetores por índice). https://developers.cloudflare.com/vectorize/platform/limits/ (acesso em 2026-12-13).
