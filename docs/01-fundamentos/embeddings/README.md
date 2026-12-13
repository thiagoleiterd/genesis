---
status: verificado
etapas_criticas: [documento, modelo de embedding, vetor, consulta, similaridade, ranking]
resumo_modulo: "Como um texto vira um vetor de números em que o significado vira distância, e por que isso permite achar 'encerrar plano' quando a pessoa busca 'cancelar assinatura'. Explica similaridade de cosseno, limite de entrada e por que o vizinho mais próximo nem sempre é a resposta certa."
revisar_em: 2027-06-10
---

# Embeddings

## Definição

Um **embedding** é a representação numérica de um texto que permite medir a semelhança de significado entre textos. [[1]](https://platform.claude.com/docs/en/build-with-claude/embeddings) Na prática, é um **vetor**, uma lista de números de ponto flutuante (com casas decimais), e a distância entre dois vetores mede o quanto os textos se relacionam. [[2]](https://developers.openai.com/api/docs/guides/embeddings) Quem o produz é um **modelo de embedding**, uma rede neural treinada para que textos de significado parecido fiquem próximos no espaço dos vetores. [[3]](https://arxiv.org/html/1908.10084) Cada número da lista é uma **dimensão** do vetor. Ranquear textos pela proximidade com a consulta é a **busca semântica**, em contraste com a **busca por palavras**, que só encontra textos que repetem as palavras da consulta.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), mantém uma central de ajuda com seis artigos: "Como encerrar o plano", "Reembolso de compras", "Cobrança duplicada", "Rastreio de pedido", "Alterar endereço de entrega" e "Redefinir a senha". O campo de busca atual só encontra palavras iguais. Ela escreve três perguntas como um cliente escreveria, cada uma com o artigo que deveria aparecer em primeiro lugar, e roda a busca por palavras (ignorando palavras de ligação como "de", "meu" e "quero"):

| Pergunta do cliente | Artigo certo | Palavras em comum com algum artigo |
| --- | --- | --- |
| quero cancelar minha assinatura | Como encerrar o plano | nenhuma |
| quero meu dinheiro de volta | Reembolso de compras | nenhuma |
| meu pedido não chegou | Rastreio de pedido | "pedido", em três artigos ao mesmo tempo |

O cliente diz "cancelar assinatura" e o artigo diz "encerrar plano", então não há palavra para casar. Marina troca a busca por embeddings. O experimento foi executado em 2026-12-12 na CPU, com Python 3.12.3, `sentence-transformers` 6.3.0, `torch` 2.15.0 e `numpy` 2.4.6, usando um modelo multilíngue pequeno que roda localmente, o `paraphrase-multilingual-MiniLM-L12-v2`. Cada artigo vira um vetor uma única vez, e cada pergunta vira outro vetor na hora da busca:

```python
from sentence_transformers import SentenceTransformer

modelo = SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
vetores = modelo.encode(artigos, normalize_embeddings=True)  # 6 vetores de 384 números
consulta = modelo.encode(['quero meu dinheiro de volta'], normalize_embeddings=True)[0]
similaridades = vetores @ consulta  # um número por artigo
```

O resultado, com a similaridade (um número maior significa mais perto) do artigo que ficou em primeiro lugar e a do artigo certo:

| Pergunta do cliente | Artigo certo | Primeiro lugar (similaridade) | Artigo certo (similaridade) |
| --- | --- | --- | --- |
| quero cancelar minha assinatura | Como encerrar o plano | Redefinir a senha (0,456) | 0,449, em segundo |
| quero meu dinheiro de volta | Reembolso de compras | Reembolso de compras (0,513) | 0,513, em primeiro |
| meu pedido não chegou | Rastreio de pedido | Alterar endereço de entrega (0,474) | 0,333, em segundo |

Um acerto em três, contra zero da busca por palavras. Mas o acerto vem sem palavra nenhuma em comum, e os dois erros deixam Marina com perguntas: o que o modelo guarda nesses 384 números, como a busca escala quando os seis artigos virarem seis mil, por que a senha ganhou do plano por 0,007 e o que muda se ela trocar de modelo.

## Como Funciona na Prática

A busca por palavras falhou porque compara letras, não significado: "cancelar" e "encerrar" não têm nada em comum na escrita. O modelo de embedding lê o texto (já dividido em [tokens](../tokens/README.md)) e devolve um vetor de tamanho fixo para aquele modelo, qualquer que seja o tamanho da frase; essa é a ideia do Sentence-BERT, uma rede (siamesa, com duas cópias idênticas) que produz vetores de tamanho fixo para as frases de entrada. [[4]](https://arxiv.org/html/1908.10084) O tamanho é uma escolha do modelo. O MiniLM de Marina usa 384 dimensões, o `text-embedding-3-small` da OpenAI usa 1536 por padrão e o `text-embedding-3-large`, 3072, [[5]](https://developers.openai.com/api/docs/guides/embeddings) e o `voyage-4` da Voyage AI usa 1024 por padrão. [[6]](https://platform.claude.com/docs/en/build-with-claude/embeddings) Olhando um vetor, nada se lê: os cinco primeiros números do artigo de rastreio são -0,070, 0,011, -0,053, -0,015 e -0,007, e sozinhos eles não significam nada. O significado só aparece quando dois vetores são comparados.

A comparação usada na prática é a **similaridade de cosseno**: o cosseno do ângulo entre dois vetores, que fica mais alto quanto mais eles apontam para a mesma direção. A OpenAI recomenda esse cálculo e observa que, como seus vetores têm comprimento 1, ele sai de um **produto escalar** (multiplicar os dois vetores número a número e somar). [[7]](https://developers.openai.com/api/docs/guides/embeddings) A documentação da Voyage AI diz o mesmo dos seus vetores: cosseno e produto escalar são equivalentes, e o produto escalar é mais rápido. [[8]](https://platform.claude.com/docs/en/build-with-claude/embeddings) No modelo local de Marina o vetor bruto não vem com comprimento 1: as normas dos seis artigos ficaram entre 3,5 e 4,4. Por isso o código acima passa `normalize_embeddings=True`, que pede para **normalizar** cada vetor, isto é, dividi-lo pelo seu comprimento para que ele passe a medir 1. Depois disso, `vetores @ consulta` é o cosseno: conferi calculando o cosseno à mão para a pergunta do reembolso e o resultado foi o mesmo.

O motivo de separar o trabalho em "vetor do artigo, uma vez" e "vetor da pergunta, na hora" é custo. Os autores do Sentence-BERT mostram o que acontece sem isso: com o BERT comparando duas frases de cada vez, achar o par mais parecido numa coleção de 10 mil frases exige cerca de 50 milhões de inferências, [[9]](https://arxiv.org/html/1908.10084) algo como 65 horas numa GPU V100; com vetores por frase e cosseno, o trabalho cai para uns 5 segundos. [[10]](https://arxiv.org/html/1908.10084) Os seis artigos de Marina não sentem a diferença, mas seis mil sentiriam: a cada busca, só a pergunta passa pelo modelo, e comparar com os vetores guardados é uma conta barata. Como guardar milhões de vetores e achar os mais próximos sem comparar com todos é assunto dos cards de busca vetorial e de vector database.

Agora o erro. Na pergunta sobre cancelar, o artigo de senha (0,456) ganhou do de encerrar o plano (0,449) por 0,007, uma margem que o modelo pequeno não sustenta. Marina repetiu o teste com dois modelos maiores: o `paraphrase-multilingual-mpnet-base-v2` (768 dimensões) e o `bge-m3` (1024). A pergunta do cancelamento passou a acertar nos dois, com o artigo certo em 0,591 e 0,558, bem acima do segundo lugar.

| Modelo | Dimensões | Cancelar assinatura | Dinheiro de volta | Pedido não chegou | Acertos |
| --- | --- | --- | --- | --- | --- |
| MiniLM | 384 | errou | acertou | errou | 1 de 3 |
| mpnet | 768 | acertou | acertou | errou | 2 de 3 |
| bge-m3 | 1024 | acertou | acertou | errou | 2 de 3 |

Três perguntas são uma anedota, não um benchmark, mas a tabela ensina duas coisas. A primeira é que a pergunta do pedido errou nos três modelos, sempre com o artigo de endereço à frente e o de rastreio em segundo. Uma explicação plausível (que este teste não verificou) é que os dois artigos falam de pedidos e entrega, e o embedding mede proximidade de assunto, não qual texto responde à pergunta. A segunda é que o valor da similaridade só tem sentido dentro de um modelo: o artigo certo teve 0,449, 0,591 e 0,558 nos três, então não existe um limiar fixo como "acima de 0,5 está certo" que valha para todos.

O último ponto é o limite de entrada. O MiniLM só lê até 128 tokens (o atributo `max_seq_length` do modelo). Marina testou um artigo de 171 tokens que repete uma frase institucional e só no fim diz "Para cancelar a assinatura, abra Conta > Plano." A mesma frase sozinha, com 15 tokens, teve similaridade 0,786 com a pergunta "quero cancelar minha assinatura"; dentro do texto longo, 0,121. O tokenizador chegou a avisar que o texto passava do máximo (171 contra 128), e o resultado é o esperado de um **truncamento**, quando o texto passa do limite e o modelo só considera o início: a frase que respondia à pergunta ficou depois do token 128. Os limites dos serviços são bem mais largos (8192 na coluna *Max input* da tabela dos modelos `text-embedding-3` da OpenAI, que não diz a unidade, mas cobra por token, [[11]](https://developers.openai.com/api/docs/guides/embeddings) e 32 mil na coluna *Context length* do `voyage-4`), [[12]](https://platform.claude.com/docs/en/build-with-claude/embeddings) mas o vetor continua sendo um só para o texto inteiro, e dividir documentos longos em pedaços é o assunto do card de chunking.

## Diagrama

![Como um embedding funciona: documentos e consultas passam pelo mesmo modelo de embedding, viram vetores, são comparados por similaridade de cosseno e geram um ranking, com os riscos de texto cortado no limite e de o vizinho mais próximo não ser o certo](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue o caminho dos artigos e das perguntas de Marina até o ranking:

- *Documento:* cada artigo da central de ajuda, que passa pelo modelo uma única vez e depois fica guardado como vetor.
- *Modelo de embedding:* a rede que lê o texto e devolve o vetor; o mesmo modelo precisa servir para os artigos e para as perguntas (caixa vermelha ao lado: o texto que passa do limite de entrada é cortado).
- *Vetor:* a lista de números de tamanho fixo (384 no exemplo) em que o significado do texto vira posição.
- *Consulta:* a pergunta do cliente, que passa pelo modelo a cada busca.
- *Similaridade:* o cosseno entre o vetor da pergunta e cada vetor guardado.
- *Ranking:* os artigos ordenados do mais próximo ao mais distante; o primeiro da fila pode estar errado (caixa vermelha abaixo).

## Trade-offs e Armadilhas Comuns

Cinco cuidados valem anotação para a central de ajuda de Marina.

- O vizinho mais próximo não é a resposta certa. Os três modelos colocaram "Alterar endereço de entrega" na frente de "Rastreio de pedido". Na prática, o embedding tende a medir proximidade de assunto, não qual texto responde à pergunta; para saber quão bom ele é, é preciso medir com perguntas reais e o artigo certo marcado à mão, como Marina fez com três perguntas (pouco) e o conjunto de perguntas com respostas conhecidas é assunto do card de golden set.
- Texto maior que o limite perde o fim em silêncio. O erro não aparece como exceção, só como similaridade baixa (0,121 contra 0,786 no teste). Meça os tokens de cada texto antes de gerar o embedding e divida o que passar.
- Vetores de modelos diferentes não se misturam. Dimensões diferentes (384, 768, 1024, 1536) nem permitem a conta, e mesmo com o mesmo tamanho cada modelo organiza o espaço à sua maneira, então trate a troca de modelo como motivo para recalcular todos os vetores. A Anthropic, por exemplo, não oferece um modelo de embedding próprio e cita a Voyage AI como um dos provedores possíveis, [[13]](https://platform.claude.com/docs/en/build-with-claude/embeddings) então quem gera texto com Claude precisa de outro fornecedor ou de um modelo local como o do exemplo. Alguns serviços ainda pedem que se diga se o texto é uma pergunta ou um documento (`input_type` na Voyage AI), o que, segundo a documentação, pode melhorar a qualidade da busca; [[14]](https://platform.claude.com/docs/en/build-with-claude/embeddings) esse parâmetro é específico desse fornecedor.
- Não confie em vetores que ninguém normalizou. Se o modelo não devolve vetores de comprimento 1 (o do exemplo não devolvia), o produto escalar deixa de ser o cosseno. O mesmo vale ao encurtar um vetor depois de gerado: a OpenAI avisa que, ao mudar a dimensão manualmente, é preciso normalizar de novo. [[15]](https://developers.openai.com/api/docs/guides/embeddings)
- Custo de gerar e de guardar. A OpenAI cobra o embedding pelos tokens da entrada. [[16]](https://developers.openai.com/api/docs/guides/embeddings) Com a estimativa da própria tabela, de 62.500 páginas por dólar no `text-embedding-3-small` supondo 800 tokens por página, [[17]](https://developers.openai.com/api/docs/guides/embeddings) cinco mil artigos de uma página (cerca de 4 milhões de tokens) custariam perto de US$ 0,08. São números da documentação em 2026-12-12 e podem mudar. Guardar custa mais do que gerar: um vetor de 1024 dimensões em ponto flutuante de 32 bits (4 bytes por número) [[18]](https://platform.claude.com/docs/en/build-with-claude/embeddings) ocupa 4.096 bytes, ou cerca de 4,1 GB para um milhão de textos (o MiniLM, com 384 dimensões, ocuparia 1.536 bytes por vetor), então escolher o modelo que acertou mais também é escolher quanto espaço guardar. A Voyage AI oferece vetores com menos bits, que reduzem armazenamento e memória em 4 vezes ou 32 vezes, [[19]](https://platform.claude.com/docs/en/build-with-claude/embeddings) e a OpenAI permite encurtar o vetor com o parâmetro `dimensions`, [[20]](https://developers.openai.com/api/docs/guides/embeddings) ambos trocando um pouco de precisão por espaço.

Quando não usar: se o cliente busca algo literal, como o número de um pedido ou o código de um produto, a busca por palavras responde melhor e mais barato. Os dois métodos podem trabalhar juntos, assunto do card de busca híbrida. Os modelos `text-embedding-3` também não conhecem eventos posteriores a setembro de 2021, [[21]](https://developers.openai.com/api/docs/guides/embeddings) o que pesa pouco em ajuda de loja, mas pode pesar com assuntos recentes.

## Termos Novos

- **Embedding** — representação numérica de um texto, na prática um vetor produzido por um modelo, em que textos de significado parecido ficam próximos.
- **Vetor** — lista de números de ponto flutuante; no embedding, de tamanho fixo para cada modelo.
- **Modelo de embedding** — rede neural treinada para transformar um texto em um vetor que preserva o significado como distância.
- **Dimensão** — cada posição (cada número) de um vetor; o número de dimensões é o tamanho do vetor.
- **Busca semântica** — busca que ranqueia os textos pela proximidade de significado com a consulta, comparando embeddings.
- **Busca por palavras** — busca que só encontra textos que contêm as palavras da consulta.
- **Similaridade de cosseno** — medida de proximidade entre dois vetores: o cosseno do ângulo entre eles, mais alto quanto mais apontam para a mesma direção.
- **Produto escalar** — conta que multiplica dois vetores número a número e soma os resultados.
- **Normalizar** — dividir um vetor pelo seu comprimento para que ele passe a medir 1.
- **Truncamento** — corte do texto que passa do limite de entrada do modelo, que passa a considerar só o início.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina testou três modelos nas mesmas três perguntas: o MiniLM (384 dimensões) acertou 1 de 3, e o mpnet (768) e o bge-m3 (1024) acertaram 2 de 3. O que ela deve concluir sobre a escolha do modelo, que custos entram nessa decisão e o que deve fazer antes de confiar no resultado?

   *Resposta:* Trocar o MiniLM por um modelo maior ajudou, mas só em parte: o mpnet e o bge-m3 acertaram a pergunta do cancelamento, que o MiniLM perdeu por 0,007 (senha 0,456 contra plano 0,449), mas os três erraram a pergunta do pedido, com "Alterar endereço de entrega" à frente de "Rastreio de pedido". Entram na conta o espaço (4 bytes por número, então 4.096 bytes por vetor de 1024 dimensões contra 1.536 do MiniLM), a cobrança por token nos serviços pagos [[16]](https://developers.openai.com/api/docs/guides/embeddings) e o fato de que trocar de modelo exige recalcular todos os vetores. Antes de confiar, ela deve lembrar que três perguntas são uma anedota, não um benchmark: precisa medir com perguntas reais e o artigo certo marcado à mão, e não pode fixar um limiar como "acima de 0,5 está certo", porque o artigo certo teve 0,449, 0,591 e 0,558 nos três modelos.

2. *Pergunta (falha ou armadilha):* Um colega indexa artigos longos (171 tokens) com o MiniLM e reclama que a busca não acha o artigo cuja resposta está no final do texto, embora não haja erro nenhum no código. O que está acontecendo, como o doc mostra isso com números e como evitar?

   *Resposta:* O MiniLM só lê até 128 tokens, então o texto de 171 tokens sofre truncamento: a frase que respondia à pergunta ficou depois do token 128 e não entrou no vetor, sem exceção alguma. No teste do doc, a mesma frase sozinha (15 tokens) teve similaridade 0,786 com "quero cancelar minha assinatura", e dentro do texto longo só 0,121; o tokenizador ainda avisou que o texto passava do máximo (171 contra 128). Para evitar, meça os tokens de cada texto antes de gerar o embedding e divida o que passar do limite (assunto do card de chunking). Os serviços têm limites bem maiores, como 8192 na tabela da OpenAI [[11]](https://developers.openai.com/api/docs/guides/embeddings) e 32 mil no `voyage-4`, [[12]](https://platform.claude.com/docs/en/build-with-claude/embeddings) mas o vetor continua sendo um só para o texto inteiro.

3. *Pergunta (número, limite ou caso novo):* Marina vai indexar 5 mil artigos de uma página cada, com vetores de 1024 dimensões em ponto flutuante de 32 bits. Quanto custa gerar os embeddings com o `text-embedding-3-small` segundo a estimativa do doc, quanto espaço um milhão de vetores desse tipo ocupa e como reduzir esse espaço?

   *Resposta:* Pela tabela da OpenAI, o `text-embedding-3-small` rende 62.500 páginas por dólar supondo 800 tokens por página, [[17]](https://developers.openai.com/api/docs/guides/embeddings) então 5 mil artigos (cerca de 4 milhões de tokens) custariam perto de US$ 0,08, número de 2026-12-12 que pode mudar. Um vetor de 1024 dimensões em ponto flutuante de 32 bits ocupa 4.096 bytes, ou cerca de 4,1 GB para um milhão de textos, e guardar custa mais do que gerar. Para reduzir, a Voyage AI oferece vetores com menos bits, que cortam armazenamento e memória em 4 ou 32 vezes, [[19]](https://platform.claude.com/docs/en/build-with-claude/embeddings) e a OpenAI permite encurtar o vetor com o parâmetro `dimensions`, [[20]](https://developers.openai.com/api/docs/guides/embeddings) normalizando de novo se o vetor for encurtado depois de gerado. [[15]](https://developers.openai.com/api/docs/guides/embeddings) As duas opções trocam um pouco de precisão por espaço.

## Referências

1. Anthropic. *Embeddings*, parágrafo de abertura. https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
2. OpenAI. *Vector embeddings*, seção What are embeddings?. https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
3. Reimers, N.; Gurevych, I. *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks*, seção 1, nota sobre "semantically meaningful". https://arxiv.org/html/1908.10084 (acesso em 2026-12-12).
4. Reimers, N.; Gurevych, I. *Sentence-BERT*, seção 1, parágrafo sobre a arquitetura siamesa. https://arxiv.org/html/1908.10084 (acesso em 2026-12-12).
5. OpenAI. *Vector embeddings*, seção How to get embeddings. https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
6. Anthropic. *Embeddings*, seção Available models (voyage-4). https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
7. OpenAI. *Vector embeddings*, seção FAQ, Which distance function should I use?. https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
8. Anthropic. *Embeddings*, seção FAQ, Which similarity function should I use?. https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
9. Reimers, N.; Gurevych, I. *Sentence-BERT*, Abstract (50 milhões de inferências para 10 mil frases). https://arxiv.org/html/1908.10084 (acesso em 2026-12-12).
10. Reimers, N.; Gurevych, I. *Sentence-BERT*, Abstract (de 65 horas para cerca de 5 segundos). https://arxiv.org/html/1908.10084 (acesso em 2026-12-12).
11. OpenAI. *Vector embeddings*, seção Embedding models (coluna Max input). https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
12. Anthropic. *Embeddings*, seção Available models (coluna Context length). https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
13. Anthropic. *Embeddings*, seção How to get embeddings with Anthropic. https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
14. Anthropic. *Embeddings*, seção FAQ, When and how should I use the input_type parameter?. https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
15. OpenAI. *Vector embeddings*, seção Reducing embedding dimensions (normalizar ao mudar a dimensão). https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
16. OpenAI. *Vector embeddings*, seção What are embeddings? (cobrança por token). https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
17. OpenAI. *Vector embeddings*, seção Embedding models (páginas por dólar, 800 tokens por página). https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
18. Anthropic. *Embeddings*, seção FAQ, What quantization options are available? (opção float). https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
19. Anthropic. *Embeddings*, seção FAQ, What quantization options are available?. https://platform.claude.com/docs/en/build-with-claude/embeddings (acesso em 2026-12-12).
20. OpenAI. *Vector embeddings*, seção Reducing embedding dimensions (parâmetro dimensions). https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
21. OpenAI. *Vector embeddings*, seção FAQ, Do V3 embedding models know about recent events?. https://developers.openai.com/api/docs/guides/embeddings (acesso em 2026-12-12).
