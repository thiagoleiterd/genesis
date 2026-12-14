---
status: verificado
etapas_criticas: [pergunta, busca vetorial, candidatos, reranker, top-k, prompt]
resumo_modulo: "Como reordenar os candidatos da busca vetorial com um reranker, que lê pergunta e chunk juntos, para que só os melhores cheguem ao prompt. Mostra em dados sintéticos o que o número de candidatos muda, por que o chunk certo fora da lista não tem conserto e o que custa pontuar um par por candidato."
revisar_em: 2027-06-12
---

# Reranking

## Definição

**Reranking** (reordenação) é a etapa que reordena os resultados de uma busca: um **reranker** recebe a pergunta e uma lista de documentos e os ordena do mais ao menos relevante para aquela pergunta. [[1]](https://docs.cohere.com/docs/rerank-overview) Os documentos são, em geral, os **candidatos**: os resultados preliminares de uma busca por embeddings (a [busca vetorial](../busca-vetorial/README.md)), que o reranker refina. [[2]](https://docs.voyageai.com/docs/reranker) Num RAG, a busca traz muitos candidatos, o reranker pontua cada um e só os melhores seguem para o prompt: no teste da Anthropic, 150 candidatos e 20 no prompt. [[3]](https://www.anthropic.com/research/contextual-retrieval)

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), terminou a [busca vetorial](../busca-vetorial/README.md) com um problema pequeno e teimoso. A pergunta "que dia é cobrado o plano Premium?" trouxe a seção "Como assinar" em primeiro lugar e a seção "Cobrança", a que responde, em segundo, por 0,0037 de diferença. Com `k = 1`, o cliente recebe o chunk errado; com `k = 2`, recebe os dois, em toda pergunta. Marina quer algo que decida entre eles antes do prompt.

Para medir isso sem baixar nenhum modelo, o exemplo é uma reprodução em miniatura, toda sintética, e os números não são os dos cards anteriores. Há 15 chunks (3 planos, 5 seções cada, com os textos curtos escritos para este doc e o plano e a seção na frente, como no [chunking](../chunking/README.md)) e 12 perguntas (cancelamento, reembolso, cobrança e suporte de cada plano). A primeira etapa é uma busca vetorial minúscula: cada texto vira um vetor de 128 números, em que cada trigrama de caracteres (trecho de 3 letras) é mapeado por uma função de hash (que transforma o trecho num número fixo) a uma das 128 posições, e a posição conta quantas vezes isso ocorreu. A segunda é um reranker de brinquedo, que pontua cada par (pergunta, chunk) somando o peso dos termos da pergunta que aparecem no chunk (termos raros pesam mais) e o dos pares de termos vizinhos que aparecem na mesma ordem. Não é um modelo treinado: serve só para mostrar onde um reranker entra no fluxo.

```python
vetor_pergunta = vetor(pergunta)
ordem = sorted(chunks, key=lambda c: -produto(vetor_pergunta, c['vetor']))
candidatos = ordem[:5]  # etapa 1: busca vetorial
melhores = sorted(candidatos, key=lambda c: -pontuar(pergunta, c))[:2]  # etapa 2: reranking
```

Executado em 2026-12-14 com Python 3.12.16 (imagem `python:3.12-slim`), só biblioteca padrão, num container de 256 MB, 1 CPU, 64 processos e sem rede, em 0,7 s. Para a pergunta da cobrança do Premium, os cinco candidatos e suas pontuações nas duas etapas foram estes (as pontuações das duas etapas têm escalas diferentes e não se comparam):

| Posição na busca | Pontuação da busca | Pontuação do reranker | Chunk |
| --- | --- | --- | --- |
| 1 | 0,6660 | 0,3771 | Premium > Como assinar |
| 2 | 0,6281 | 0,3771 | Premium > Cancelamento |
| 3 | 0,6270 | 0,8000 | Premium > Cobrança |
| 4 | 0,6081 | 0,3771 | Premium > Reembolso |
| 5 | 0,5942 | 0,5159 | Empresarial > Cobrança |

O chunk certo estava em terceiro na busca e passou a primeiro depois do reranker. Nas 12 perguntas, a busca sozinha acertou o primeiro lugar em 6 e o reranker, aplicado aos 5 primeiros candidatos, em 12. Isso deixa três dúvidas: por que a busca não enxergou o que o reranker enxergou, por que não pontuar todos os chunks desde o começo e o que acontece quando o chunk certo nem chega à lista de candidatos.

## Como Funciona na Prática

A busca errou por causa de como ela foi feita. Um modelo de embedding codifica a pergunta e cada documento separadamente, [[4]](https://docs.voyageai.com/docs/reranker) e por isso é chamado de **bi-encoder** (a Sentence Transformers usa esse nome para o modelo que gera os vetores da busca). [[5]](https://www.sbert.net/examples/applications/retrieve_rerank/README.html) Como a codificação é separada, o vetor de cada chunk já existe antes de a pergunta chegar e tem de servir para todas as perguntas possíveis, e a comparação final é uma conta entre dois vetores. É um arranjo em que "Como assinar" pode ficar 0,0390 à frente de "Cobrança", como no exemplo de cima: cada vetor resume o chunk inteiro, e nenhum deles sabia o que esta pergunta queria.

O reranker é um **cross-encoder**: em vez de codificar cada texto sozinho, ele processa o par pergunta e documento junto. [[4]](https://docs.voyageai.com/docs/reranker) Na biblioteca Sentence Transformers, o par entra de uma vez num modelo, que devolve uma única nota entre 0 e 1 para aquele documento e aquela pergunta, a **pontuação de relevância**. [[6]](https://www.sbert.net/examples/applications/retrieve_rerank/README.html) O paper de Nogueira e Cho, que usa o BERT (um modelo de linguagem pré-treinado) como reranker, entrega a pergunta como a primeira frase e o trecho como a segunda, [[7]](https://arxiv.org/html/1901.04085) calcula a probabilidade de relevância de cada trecho de forma independente e ordena por ela. [[8]](https://arxiv.org/html/1901.04085) No brinquedo de Marina, a nota vem da mesma ideia, em escala mínima: para "que dia é cobrado o plano Premium?", o chunk "Cobrança" contém as quatro raízes de termo da pergunta (dia, cobra-, plano e premi-, já que "cobrado" e "cobrança" começam com as mesmas cinco letras), e chega a 0,8000. "Como assinar" tem só duas das quatro (plano e premi-) e fica em 0,3771. Três dos cinco candidatos empataram em 0,3771, e a ordem da busca desempata. É uma conta que só existe quando pergunta e chunk estão juntos, e é essa a diferença que importa.

A consequência é o custo. O reranker precisa de uma passada para cada par, e, como o par inclui a pergunta, a nota não pode ser calculada de antemão, como se faz com os vetores dos chunks. A Sentence Transformers avisa que pontuar milhares ou milhões de pares seria lento, [[9]](https://www.sbert.net/examples/applications/retrieve_rerank/README.html) e por isso usa o recuperador para montar um conjunto de, por exemplo, 100 candidatos, que o cross-encoder reordena. [[10]](https://www.sbert.net/examples/applications/retrieve_rerank/README.html) O paper de Nogueira e Cho descreve o mesmo desenho em duas etapas: uma recuperação padrão (como o BM25, uma busca por palavras), de uns mil documentos, e uma segunda etapa que pontua cada um com um método mais caro. [[11]](https://arxiv.org/html/1901.04085) É a resposta à segunda dúvida de Marina: com os 15 chunks do exemplo, pontuar todos custaria 180 pares nas 12 perguntas, contra 60 com 5 candidatos; com os 75.215 chunks do teste do card de busca vetorial, seriam 75.215 pares por pergunta contra 5. Os serviços também impõem tetos: a Cohere aceita até 10.000 documentos por requisição no `rerank-v5.0`, [[12]](https://docs.cohere.com/docs/reranking-best-practices) e a Voyage, 1.000. [[13]](https://docs.voyageai.com/docs/reranker) São limites de acesso em 2026-12-14 e podem mudar. Na Voyage, o parâmetro `top_k` diz quantos documentos mais relevantes devolver, [[14]](https://docs.voyageai.com/docs/reranker) e o retorno traz a lista de pontuações de relevância. [[15]](https://docs.voyageai.com/docs/reranker)

O número de candidatos, N, é a decisão que decide o resto. O reranker só reordena o que a busca trouxe, e a terceira dúvida de Marina aparece na tabela abaixo, que repete as 12 perguntas com N diferentes:

| N candidatos | Chunk certo entre os N da busca | Chunk certo em 1º depois do reranker |
| --- | --- | --- |
| 1 | 6 de 12 | 6 de 12 |
| 2 | 9 de 12 | 9 de 12 |
| 3 | 11 de 12 | 11 de 12 |
| 5 | 12 de 12 | 12 de 12 |
| 15 (todos) | 12 de 12 | 12 de 12 |

Com N = 1 não há o que reordenar, e em nenhuma linha a terceira coluna passa da segunda: se o chunk certo ficou de fora, nenhum reranker o traz de volta. Com N = 3, o reranker já tira o resultado de 6 para 11 de 12. Marina ganha com N = 5, que custa 5 pares por pergunta. O brinquedo, porém, só funciona enquanto a pergunta repete as palavras do chunk. Em três perguntas reescritas sem elas ("quando o Premium tira o dinheiro do meu cartão?", e as equivalentes do Básico e do Empresarial), a busca colocou a seção de cobrança em 4º, 3º e 6º lugar, e o reranker de brinquedo não acertou nenhuma em primeiro lugar (2º, 2º e fora da lista, porque o 6º lugar não entrou nos 5 candidatos). Um reranker treinado, como o do paper, estima a probabilidade de o trecho ser relevante para a pergunta [[8]](https://arxiv.org/html/1901.04085) em vez de contar palavras em comum, mas este exemplo não mede o quanto isso ajuda.

A nota de um reranker real também pede cuidado. Na Cohere, a pontuação depende da pergunta e pode ser maior ou menor conforme a pergunta e os trechos enviados, [[16]](https://docs.cohere.com/docs/reranking-best-practices) então 0,9 numa pergunta não equivale a 0,9 em outra. Para usá-la como limiar de corte, a Cohere sugere escolher 30 a 50 perguntas representativas do domínio e medir as notas de trechos limítrofes. [[17]](https://docs.cohere.com/docs/reranking-best-practices) O que vale é a ordem. A entrada também tem limite: a Cohere trunca documentos longos (por padrão em 4.096 tokens por documento, no `rerank-v5.0`; a mesma página também descreve a divisão de documentos em pedaços maiores, então confira a versão atual), [[18]](https://docs.cohere.com/docs/reranking-best-practices) e o paper de Nogueira e Cho trunca a entrada do BERT (pergunta, trecho e separadores) em 512 tokens. [[19]](https://arxiv.org/html/1901.04085) Os chunks de Marina, com algumas dezenas de tokens, estão muito abaixo desses valores.

Fora do brinquedo, o ganho medido pela Anthropic foi grande, mas é um número de um fornecedor, nos conjuntos de dados dele. Com o reranker da Cohere somado ao Contextual Retrieval (o prefixo de contexto do card de [chunking](../chunking/README.md), aplicado também à busca por palavras BM25), a taxa de falha da recuperação entre os 20 primeiros chunks caiu 67% (de 5,7% para 1,9%). [[20]](https://www.anthropic.com/research/contextual-retrieval) A Anthropic também diz que o reranking melhora as respostas e reduz custo e latência, porque o modelo recebe menos informação, [[21]](https://www.anthropic.com/research/contextual-retrieval) mas que ele adiciona uma pequena latência mesmo com todos os chunks pontuados em paralelo, e que há um compromisso entre pontuar mais chunks, para ter mais qualidade, e menos, para pagar menos tempo e dinheiro. [[22]](https://www.anthropic.com/research/contextual-retrieval) Para Marina, isso se traduz em N e k: N = 5 candidatos para ter o chunk certo na lista, e k = 1 ou 2 no prompt, em vez de mandar sempre dois chunks só por precaução.

## Diagrama

![Como o reranking funciona: a pergunta do cliente passa pela busca vetorial, que traz N candidatos rápido; o reranker lê a pergunta junto com cada chunk candidato e reordena; o top-k vai para o prompt; os riscos são o chunk certo ficar fora dos candidatos, o custo de um par pontuado por candidato e a nota que só serve para ordenar](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue a pergunta de um cliente da loja de Marina até o prompt:

- *Pergunta do cliente:* o texto que chega, por exemplo "que dia é cobrado o plano Premium?". Ela entra duas vezes: na busca e, de novo, no reranker.
- *Busca vetorial:* transforma a pergunta em vetor e compara com o índice, como no card anterior.
- *Candidatos:* os N chunks mais próximos que a busca devolve (N = 5 no exemplo); o chunk certo precisa estar aqui, e a caixa vermelha abaixo mostra o que acontece quando N é pequeno demais.
- *Reranker:* lê a pergunta junto com cada candidato e dá uma nota por par; o custo cresce com o número de candidatos (caixa vermelha abaixo).
- *Top-k:* depois de reordenados, só os `k` melhores seguem; a nota serve para ordenar os candidatos daquela pergunta, e não como medida absoluta (caixa vermelha abaixo).
- *Prompt:* os chunks escolhidos entram no prompt do modelo.

## Trade-offs e Armadilhas Comuns

- O reranker não consegue trazer de volta o que a busca não devolveu. No exemplo, com N = 3 o resultado parou em 11 de 12 mesmo com o reranker, e a pergunta reescrita do Empresarial ficou fora da lista de 5 candidatos. Escolha N medindo em quantas perguntas o chunk certo está entre os N primeiros, e só depois ajuste o reranker.
- Cada candidato custa um par pontuado, e esse custo se paga a cada pergunta e a cada vez. No exemplo foram 60 pares para 12 perguntas com N = 5, contra 180 para pontuar tudo. Num serviço hospedado, a chamada pela rede também entra na conta de latência. Meça a latência da sua configuração antes de subir N.
- Para poucos chunks, a etapa de busca pode nem existir: a documentação da Sentence Transformers dispensa a recuperação quando só há um conjunto pequeno de parágrafos e pontua todos com o cross-encoder. [[23]](https://www.sbert.net/examples/applications/retrieve_rerank/README.html) Com os 15 chunks de Marina, pontuar todos custaria 15 pares por pergunta. Se a busca já acerta o primeiro lugar nas perguntas do seu conjunto de testes, o reranker é custo sem ganho.
- O reranker lê o texto do chunk, não o vetor. A etapa de busca precisa devolver o texto junto dos identificadores, algo que o [vector database](../vector-database/README.md) guarda como metadado de cada ponto.
- A nota não é um percentual de certeza. Compare notas só dentro da mesma pergunta; se quiser um limiar, calibre-o com perguntas suas, como a Cohere sugere.
- Nada garante que o reranker não piore uma pergunta que a busca já acertava. O brinquedo não piorou nenhuma das 12 perguntas, mas isso é consequência dos dados sintéticos: confira num conjunto de perguntas com a resposta certa marcada, que é assunto do card de [golden set](../../04-evals/golden-set/README.md).
- Os limites dos serviços (10.000 documentos na Cohere, 1.000 na Voyage, truncamento em 4.096 tokens por documento) são de 2026-12-14 e mudam. Confirme na documentação do fornecedor. Se o N que você quer passa do limite do serviço, reduza o N: dividir os candidatos em várias requisições e juntar as notas é arriscado, porque a Cohere diz que a pontuação varia com a pergunta e com os trechos enviados. [[16]](https://docs.cohere.com/docs/reranking-best-practices)

## Termos Novos

- **Reranking** — etapa que reordena os candidatos de uma busca pontuando cada um com a pergunta e o chunk lidos juntos, para que só os melhores sigam para o prompt.
- **Reranker** — componente que recebe a pergunta e uma lista de documentos e devolve uma pontuação de relevância para cada um.
- **Candidatos** — os resultados preliminares de uma busca (por exemplo, os N vizinhos mais próximos), que o reranker reordena.
- **Bi-encoder** — modelo que codifica a pergunta e cada documento separadamente, como o modelo de embedding da busca vetorial.
- **Cross-encoder** — modelo que processa a pergunta e o documento juntos, como um par, e devolve uma única nota de relevância.
- **Pontuação de relevância** — nota que o reranker dá a um par pergunta e documento; vale para ordenar candidatos de uma mesma pergunta.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Hoje Marina tem 15 chunks, mas a loja pode crescer para dezenas de milhares. Ela deve continuar mandando `k = 2` chunks da busca vetorial ou colocar um reranker? Com quantos candidatos, e o que muda se a base crescer? Qual o custo?

   *Resposta:* Com 15 chunks, pontuar todos com o reranker custaria 15 pares por pergunta, e a documentação da Sentence Transformers dispensa a etapa de recuperação quando há só um conjunto pequeno de parágrafos. [[23]](https://www.sbert.net/examples/applications/retrieve_rerank/README.html) O reranker só compensa se a busca não acerta o primeiro lugar nas perguntas de teste, e na reprodução ela acertou 6 de 12. Com o reranker sobre N = 5 candidatos, o primeiro lugar foi certo em 12 de 12, o que permite mandar `k = 1` ou `k = 2` ao prompt em vez de sempre dois chunks por precaução. O custo é de 5 pares por pergunta (60 nas 12 perguntas, contra 180 para pontuar tudo). Se a base crescer, pontuar tudo deixa de ser viável (75.215 pares por pergunta contra 5), e a busca vetorial passa a montar a lista de candidatos que o reranker reordena: a Sentence Transformers cita 100 candidatos [[10]](https://www.sbert.net/examples/applications/retrieve_rerank/README.html) e a Anthropic usou 150, [[3]](https://www.anthropic.com/research/contextual-retrieval) mas o N certo sai da medição em quantas perguntas o chunk certo está entre os N primeiros. O custo é a latência extra e o compromisso entre pontuar mais chunks, para ter mais qualidade, e menos, para gastar menos tempo e dinheiro. [[22]](https://www.anthropic.com/research/contextual-retrieval)

2. *Pergunta (falha ou armadilha):* Um colega configura a busca para devolver só 3 candidatos ao reranker, vê 11 de 12 acertos em primeiro lugar e conclui que "o reranker não funciona bem". Outro diz que é só trocar o reranker por um melhor. O que está acontecendo, e qual das duas conclusões está certa?

   *Resposta:* O reranker só reordena o que a busca trouxe. Com N = 3, o chunk certo estava entre os candidatos em 11 de 12 perguntas, e o reranker colocou os 11 em primeiro lugar, contra 6 de 12 da busca sozinha. A pergunta que falhou teve o chunk certo fora da lista, e nenhum reranker traz de volta o que a busca não devolveu. Por isso as duas conclusões estão erradas: o reranker funcionou, e trocá-lo por outro melhor não ajuda se o chunk certo nem chegou a ele. A correção é aumentar N: com N = 5 a tabela mostra 12 de 12, ao custo de 5 pares por pergunta. Escolha N medindo em quantas perguntas o chunk certo está entre os N primeiros e só depois ajuste o reranker.

3. *Pergunta (número, limite ou caso novo):* Quantos pares pergunta e chunk são pontuados nas 12 perguntas com N = 5, e quantos se os 15 chunks fossem pontuados? Se a base tivesse 75.215 chunks e Marina quisesse pontuar 2.000 candidatos por pergunta, os limites de documentos por requisição citados no doc permitiriam? E o que ela deve fazer com a nota do reranker?

   *Resposta:* Com N = 5, são 60 pares nas 12 perguntas (12 × 5), contra 180 para pontuar os 15 chunks (12 × 15). Com 2.000 candidatos, o limite da Cohere, de até 10.000 documentos por requisição no `rerank-v5.0`, [[12]](https://docs.cohere.com/docs/reranking-best-practices) permitiria, e o da Voyage, de 1.000, [[13]](https://docs.voyageai.com/docs/reranker) não; os dois valores são de 2026-12-14 e podem mudar. Na Voyage, Marina deveria reduzir o N a no máximo 1.000, em vez de dividir os candidatos em várias requisições, já que a pontuação varia com a pergunta e com os trechos enviados. [[16]](https://docs.cohere.com/docs/reranking-best-practices) A nota serve para ordenar os candidatos de uma mesma pergunta e não é um percentual de certeza. Se ela quiser um limiar de corte, a Cohere sugere calibrá-lo com 30 a 50 perguntas representativas do domínio. [[17]](https://docs.cohere.com/docs/reranking-best-practices)

## Referências

1. Cohere. *An Overview of Cohere's Rerank Model*, seção How Rerank Works. https://docs.cohere.com/docs/rerank-overview (acesso em 2026-12-14).
2. Voyage AI. *Rerankers*, parágrafo de abertura (candidatos). https://docs.voyageai.com/docs/reranker (acesso em 2026-12-14).
3. Anthropic. *Introducing Contextual Retrieval*, seção Further boosting performance with Reranking (passos). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
4. Voyage AI. *Rerankers*, parágrafo de abertura (embeddings separados, cross-encoder). https://docs.voyageai.com/docs/reranker (acesso em 2026-12-14).
5. Sentence Transformers. *Retrieve & Re-Rank*, seção Retrieve & Re-Rank Pipeline. https://www.sbert.net/examples/applications/retrieve_rerank/README.html (acesso em 2026-12-14).
6. Sentence Transformers. *Retrieve & Re-Rank*, seção Re-Ranker: Cross-Encoder (nota de 0 a 1). https://www.sbert.net/examples/applications/retrieve_rerank/README.html (acesso em 2026-12-14).
7. Nogueira, R.; Cho, K. *Passage Re-ranking with BERT*, seção 2 (Method, entrada do modelo). https://arxiv.org/html/1901.04085 (acesso em 2026-12-14).
8. Nogueira, R.; Cho, K. *Passage Re-ranking with BERT*, seção 2 (Method, pontuação independente). https://arxiv.org/html/1901.04085 (acesso em 2026-12-14).
9. Sentence Transformers. *Retrieve & Re-Rank*, seção Re-Ranker: Cross-Encoder (custo de pontuar muitos pares). https://www.sbert.net/examples/applications/retrieve_rerank/README.html (acesso em 2026-12-14).
10. Sentence Transformers. *Retrieve & Re-Rank*, seção Re-Ranker: Cross-Encoder (100 candidatos). https://www.sbert.net/examples/applications/retrieve_rerank/README.html (acesso em 2026-12-14).
11. Nogueira, R.; Cho, K. *Passage Re-ranking with BERT*, seção 2 (Task). https://arxiv.org/html/1901.04085 (acesso em 2026-12-14).
12. Cohere. *Best Practices for using Rerank*, seção Max Number of Documents. https://docs.cohere.com/docs/reranking-best-practices (acesso em 2026-12-14).
13. Voyage AI. *Rerankers*, seção Python API (limite de documentos). https://docs.voyageai.com/docs/reranker (acesso em 2026-12-14).
14. Voyage AI. *Rerankers*, seção Python API (parâmetro top_k). https://docs.voyageai.com/docs/reranker (acesso em 2026-12-14).
15. Voyage AI. *Rerankers*, seção Python API (pontuações devolvidas). https://docs.voyageai.com/docs/reranker (acesso em 2026-12-14).
16. Cohere. *Best Practices for using Rerank*, seção Interpreting Results. https://docs.cohere.com/docs/reranking-best-practices (acesso em 2026-12-14).
17. Cohere. *Best Practices for using Rerank*, seção Interpreting Results (limiar). https://docs.cohere.com/docs/reranking-best-practices (acesso em 2026-12-14).
18. Cohere. *Best Practices for using Rerank*, seção Max Number of Documents (truncamento). https://docs.cohere.com/docs/reranking-best-practices (acesso em 2026-12-14).
19. Nogueira, R.; Cho, K. *Passage Re-ranking with BERT*, seção 2 (Method, limite de 512 tokens). https://arxiv.org/html/1901.04085 (acesso em 2026-12-14).
20. Anthropic. *Introducing Contextual Retrieval*, seção Further boosting performance with Reranking (Performance improvements). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
21. Anthropic. *Introducing Contextual Retrieval*, seção Further boosting performance with Reranking. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
22. Anthropic. *Introducing Contextual Retrieval*, seção Cost and latency considerations. https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
23. Sentence Transformers. *Retrieve & Re-Rank*, seção Example Scripts (busca dentro de um documento). https://www.sbert.net/examples/applications/retrieve_rerank/README.html (acesso em 2026-12-14).
