---
status: verificado
etapas_criticas: [pergunta, BM25, embedding, ranking, fusão, top-k, prompt]
resumo_modulo: "Como combinar a busca por palavras (BM25) com a busca vetorial: o BM25 acerta códigos de erro e nomes de produto, a vetorial acerta as perguntas reescritas, e a fusão junta os dois rankings. Mostra em dados sintéticos onde cada uma erra, o que a fusão RRF e a combinação linear mudam e por que a escrita diferente de um código zera o casamento."
revisar_em: 2027-06-12
---

# Busca híbrida (BM25)

## Definição

**Busca híbrida** é a técnica de rodar mais de um método de busca sobre a mesma base e juntar os resultados numa só lista ordenada; a combinação mais comum une a busca lexical, que casa palavras exatas, com a busca vetorial. [[1]](https://www.elastic.co/what-is/hybrid-search) O lado das palavras costuma usar o **BM25** (*Best Matching 25*), uma função de ranking (uma fórmula que dá a cada texto uma nota para a consulta) que procura casamentos exatos de palavras ou de trechos. [[2]](https://www.anthropic.com/research/contextual-retrieval) O lado dos significados é a [busca vetorial](../busca-vetorial/README.md) do card anterior. A etapa que junta as duas listas é a **fusão**: os resultados dos métodos são combinados num único ranking por uma estratégia de fusão. [[3]](https://www.elastic.co/what-is/hybrid-search)

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), já responde às perguntas dos clientes com a [busca vetorial](../busca-vetorial/README.md) sobre os [chunks](../chunking/README.md) das políticas. Agora a base de suporte também traz os códigos de erro do checkout e dois produtos da loja, e as perguntas mudaram: o atendente digita "o que significa o erro E-4021?", e o cliente escreve "quero desistir do plano Premium" para o chunk que diz "encerrar o plano" e se chama "Cancelamento". Marina quer saber se a busca vetorial dá conta dos dois tipos de pergunta.

Para medir sem baixar nenhum modelo, o exemplo é uma reprodução em miniatura, toda sintética, e os números não são os dos cards anteriores. Há 15 chunks (as seções Cancelamento, Reembolso e Cobrança dos 3 planos, quatro códigos de erro e os produtos "Selo Lojista Verificado" e "Webhook Relay", todos com o título na frente do texto) e 12 perguntas: 6 que citam o termo exato (códigos e nomes) e 6 reescritas sem as palavras do chunk. O BM25 é implementado à mão, sem biblioteca. O "vetor" é de brinquedo, e não um modelo de embedding: um léxico escrito para este doc agrupa palavras de mesmo sentido ("cancelamento", "encerrar", "desistir" e "sair" contam como o mesmo conceito) em 12 posições do vetor, e uma segunda parte, com peso baixo, conta trigramas de caracteres (trechos de 3 letras) por hash em 64 posições. A comparação é por cosseno, como na busca vetorial. Antes de tudo, o texto é dividido em palavras sem acento e em minúsculas, e algumas **stopwords** (palavras muito comuns, como "o", "de" e "que", que não ajudam a distinguir um chunk de outro) são descartadas; códigos como `E-4021` ficam inteiros, e não há redução de palavras à raiz ("cancelar" e "cancelamento" são palavras diferentes).

```python
def bm25(consulta, chunk, N, df, avdl, k1=1.2, b=0.75):
    nota = 0.0
    for t in tokens(consulta):  # as palavras da pergunta
        tf = chunk.count(t)  # quantas vezes aparece no chunk
        idf = math.log(1 + (N - df.get(t, 0) + 0.5) / (df.get(t, 0) + 0.5))
        nota += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(chunk) / avdl))
    return nota


def rrf(rankings, k=60):
    pontos = {}
    for ranking in rankings:  # cada ranking é uma lista de chunks em ordem
        for posicao, chunk in enumerate(ranking, start=1):
            pontos[chunk] = pontos.get(chunk, 0) + 1 / (k + posicao)
    return sorted(pontos, key=pontos.get, reverse=True)
```

Executado em 2026-12-14 com Python 3.12.16 (imagem `python:3.12-slim`), só biblioteca padrão, num container de 256 MB, 1 CPU, 64 processos e sem rede, em 0,7 s. (O trecho acima é uma versão resumida do script, que também limita cada lista a 5 chunks na fusão.) Para a pergunta do código, o ranking de cada método foi este (as notas dos dois métodos têm escalas diferentes e não se comparam):

| Posição | BM25 (nota) | Busca vetorial (cosseno) | Fusão RRF (nota) |
| --- | --- | --- | --- |
| 1 | Erro E-4021 (3,482) | Erro E-5003 (0,6871) | Erro E-5003 (0,03252) |
| 2 | Erro E-5003 (1,402) | Erro E-5010 (0,4449) | Erro E-4021 (0,03227) |
| 3 | Erro E-5010 (1,350) | Erro E-4021 (0,4382) | Erro E-5010 (0,03200) |

O chunk certo ("Erro E-4021") foi o primeiro no BM25 e o terceiro no vetor. Nas 12 perguntas, contando em quantas o chunk certo ficou em primeiro lugar (em empate de nota, o certo foi colocado por último):

| Método | 6 com termo exato | 6 reescritas | 12 no total, em 1º | 12 no total, entre os 2 primeiros |
| --- | --- | --- | --- | --- |
| BM25 | 6 | 2 | 8 | 9 |
| Busca vetorial | 3 | 6 | 9 | 10 |
| Fusão RRF | 3 | 4 | 7 | 12 |

Cada método acerta onde o outro erra, e a fusão não é o remédio óbvio: o RRF colocou o chunk certo entre os 2 primeiros em todas as 12 perguntas, mas em primeiro lugar em apenas 7. Isso deixa três dúvidas: por que cada busca erra onde erra, o que o RRF faz com as duas listas para chegar a esse resultado e se existe uma fusão melhor.

## Como Funciona na Prática

Comece pelo que a busca vetorial não enxergou. A Anthropic observa que modelos de embedding são ótimos em relações de significado, mas podem perder casamentos exatos, [[4]](https://www.anthropic.com/research/contextual-retrieval) e dá o exemplo de uma pergunta sobre o código "TS-999" numa base de suporte: o modelo pode achar conteúdo sobre códigos de erro em geral e deixar passar o chunk exato. [[5]](https://www.anthropic.com/research/contextual-retrieval) No brinquedo de Marina aconteceu a mesma coisa, por um motivo bem mais modesto: o vetor só "entendeu" a palavra erro, e o chunk E-5003 conta "Erro" e "falha" como o mesmo conceito, duas vezes, o que somou mais que os poucos trigramas de `E-4021`. O BM25 não tem esse problema porque trabalha com a palavra inteira: `E-4021` aparece em um único chunk.

Para entender por que isso funciona, é preciso olhar a nota do BM25. Ela soma, sobre as palavras da pergunta, um peso por palavra [[6]](https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables) que é o produto de dois fatores. O primeiro é o **IDF** (*inverse document frequency*, frequência inversa de documentos), que mede em quantos documentos a palavra ocorre [[7]](https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables) e dá mais peso às raras: no Lucene, `ln(1 + (N − n + 0,5) / (n + 0,5))`, com N chunks na base e n deles contendo a palavra. [[8]](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html) Na base de Marina (N = 15), `E-4021` está em 1 chunk e vale 2,367; "erro" está em 4 e vale 1,269; "cartão", em 5 e vale 1,068; "plano", em 9, vale 0,521. Uma palavra rara contribui mais para a nota final. [[9]](https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables) Por isso o código vale 4,5 vezes o que vale "plano", e o chunk do código encabeça o ranking com 3,482 contra 1,402 do segundo.

O segundo fator é a **frequência do termo** (tf, *term frequency*), o número de vezes que a palavra aparece no chunk, e ele não cresce em linha reta: a **saturação** limita o quanto uma única palavra da pergunta pode pesar na nota de um chunk, por mais vezes que ela se repita. [[10]](https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables) O **parâmetro k1** controla essa curva [[11]](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html) e, no script, com k1 = 1,2 e um chunk do tamanho médio, o peso do fator tf foi 1,000 para uma ocorrência, 1,375 para duas, 1,571 para três, 1,774 para cinco e 1,964 para dez, sempre abaixo do teto k1 + 1 = 2,2 dessa forma da fórmula, que é a que o Elasticsearch mostra no seu explain: `(tf × (k1 + 1)) / (tf + k1 × (1 − b + b × tamanho / tamanho médio))`. [[12]](https://www.elastic.co/blog/practical-bm25-part-3-considerations-for-picking-b-and-k1-in-elasticsearch) O mesmo fator inclui a **normalização por tamanho**, que desconta o chunk comprido, e o **parâmetro b** controla o quanto (o Lucene aceita b entre 0 e 1). [[13]](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html) Com b = 0,75, um chunk com o dobro do tamanho médio recebeu peso 0,710 por uma ocorrência, contra 1,000 do tamanho médio e 1,257 para a metade; com b = 0, o dobro continua em 1,000. Os valores padrão do Lucene são k1 = 1,2 e b = 0,75, [[14]](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html) e a Elastic avisa que nenhum par de valores é o melhor para todos os dados e que qualquer parâmetro alterado deve ser testado. [[15]](https://www.elastic.co/blog/practical-bm25-part-3-considerations-for-picking-b-and-k1-in-elasticsearch) Os 15 chunks de Marina têm de 9 a 14 palavras (depois de descartar as stopwords), então aqui o tamanho quase não pesou.

O BM25 também tem limites claros, e a segunda metade da tabela mostra os dois. Ele refina o **TF-IDF**, uma medida de quão importante uma palavra é para um documento numa coleção, ao considerar o tamanho do documento e aplicar a saturação. [[16]](https://www.anthropic.com/research/contextual-retrieval) Lendo a fórmula acima, ela só usa contagens (tf, IDF e tamanho do chunk) e não olha a posição das palavras. Para "meu cartão não passou", o chunk certo (E-4021, que diz "recusado") ficou em terceiro: o BM25 pôs na frente o E-5010, cuja única palavra em comum com a pergunta é "não" (a nota 2,519 vem do IDF de uma palavra que só existe nesse chunk), enquanto "passou" não aparece em nenhum. Rara não significa importante. E para "quero desistir do plano Premium", o chunk "Premium > Cancelamento" não tem "desistir", e o BM25 deu 2,662 a "Cobrança", 2,593 a "Reembolso" e 2,465 ao certo, só pelas palavras "plano" e "Premium". A busca por palavras falha quando o conteúdo relevante usa palavras diferentes das da pergunta, [[17]](https://www.elastic.co/what-is/hybrid-search) e a vetorial acertou essa pergunta com 0,864 contra 0,5655 do segundo.

Resta juntar as listas, e a primeira armadilha é somar as notas como estão. As notas do BM25 podem não ter teto, e as do cosseno ficam numa faixa fixa. [[18]](https://www.elastic.co/what-is/hybrid-search) No brinquedo, a melhor nota do BM25 por pergunta variou de 2,519 a 7,925, e a do vetor, de 0,6129 a 0,8876. O **RRF** (*Reciprocal Rank Fusion*, fusão por rank recíproco) contorna isso ignorando as notas e usando só a posição de cada chunk em cada lista: [[19]](https://www.elastic.co/what-is/hybrid-search) soma `1 / (k + posição)` por lista, e a documentação do Azure AI Search recomenda um k pequeno, como 60 (valor sujeito a mudança). [[20]](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking) A ideia é dar mais importância ao chunk que está bem colocado em várias listas, [[21]](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking) e alguns serviços deixam ponderar as consultas na fusão (no Azure AI Search, o peso vale para as consultas vetoriais). [[22]](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking) Na loja, trocar k por 1, 10, 60 e 1000 deu o mesmo resultado (7 de 12 em primeiro lugar). Já a **janela de fusão**, a quantidade de resultados que entram na fusão (`rank_window_size`, no Elasticsearch), [[23]](https://www.elastic.co/what-is/hybrid-search) pesou: com janela de 3, 5 ou 15 chunks por lista o resultado foi 7 de 12, e com janela de 1 caiu para 5 de 12.

A conta da tabela mostra por que o RRF empurrou o chunk certo para o segundo lugar. O E-5003 foi 2º no BM25 e 1º no vetor: 1/62 + 1/61 = 0,03252. O E-4021 foi 1º no BM25 e 3º no vetor: 1/61 + 1/63 = 0,03227. O BM25 estava muito mais seguro (3,482 contra 1,402), mas a posição não carrega essa diferença, e com só duas listas qualquer troca de posição entre elas vira um empate aproximado: na pergunta do Premium, "Cancelamento" e "Cobrança" ficaram com a mesma nota 0,03227. O que o RRF garante é que quem aparece bem em *qualquer* lista chegue ao topo, e foi o que mediu o "entre os 2 primeiros": 12 de 12, contra 9 do BM25 e 10 do vetor. Para Marina, isso funciona com `k = 2`: o mesmo cálculo de custo da busca vetorial, em que o `k` menor que ainda traz a resposta é o que vale. O RRF não resolve o primeiro lugar, e para isso falta usar a nota.

A outra fusão que a Elastic descreve é a **combinação linear**, que soma as notas dos dois métodos com pesos, e que exige **normalização min-max** (escalar as notas de cada lista para a faixa de 0 a 1), porque as escalas são muito diferentes. [[24]](https://www.elastic.co/what-is/hybrid-search) No script, com pesos 50% e 50%, o chunk certo ficou em primeiro em 12 de 12 perguntas, e a soma direta das notas, sem normalizar, em 11 de 12 (o erro foi justamente o "não passou": a nota alta do BM25 para o E-5010 pesou mais que o vetor). Isso é um resultado de 12 perguntas e 15 chunks, que cabem no brinquedo, e não prova que a linear vence o RRF. A Elastic diz que a linear pode superar o RRF, mas exige experimentação e é sensível ao ajuste para cada conjunto de dados, [[25]](https://www.elastic.co/what-is/hybrid-search) e recomenda o RRF como ponto de partida, pela simplicidade e pela resistência a escalas de nota incompatíveis. [[26]](https://www.elastic.co/what-is/hybrid-search) Dá para decidir entre as duas com um conjunto de perguntas com respostas marcadas, o [golden set](../../04-evals/golden-set/README.md), que mede a fusão da base de Marina, e não a de um tutorial. Na prática, Marina pode começar pelo RRF, e só trocar para a combinação linear se o golden set mostrar que o primeiro lugar importa e que ela acerta mais.

O fluxo de produção que a Anthropic descreve é o mesmo do exemplo: o BM25 busca os melhores chunks por casamento exato, a busca vetorial por similaridade, os resultados são combinados e deduplicados com uma técnica de rank fusion e só então os `k` melhores vão para o prompt. [[27]](https://www.anthropic.com/research/contextual-retrieval) Nos conjuntos dela (números do fornecedor, de 2024-09-19, sujeitos a mudança), a falha de recuperação entre os 20 primeiros chunks caiu 35% só com embeddings contextualizados (o [prefixo de contexto do chunking](../chunking/README.md)) [[28]](https://www.anthropic.com/research/contextual-retrieval) e 49% quando o BM25 também usa o texto contextualizado. [[29]](https://www.anthropic.com/research/contextual-retrieval)

## Diagrama

![Como a busca híbrida funciona: a pergunta do cliente segue por dois caminhos, o BM25 sobre as palavras e a busca vetorial por embedding e cosseno; cada caminho gera um ranking, a fusão por RRF ou combinação linear junta os dois numa lista, o top-k vira os chunks do prompt; os riscos são a grafia diferente de um código, somar notas cruas de escalas diferentes e o RRF perder a confiança e empatar](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue uma pergunta de cliente da loja de Marina até o prompt, por dois caminhos em paralelo:

- *Pergunta do cliente:* o texto que chega, por exemplo "o que significa o erro E-4021?" ou "quero desistir do plano Premium"; o mesmo texto alimenta os dois caminhos.
- *BM25 sobre as palavras:* a pergunta é dividida em palavras, sem as stopwords, e cada chunk recebe uma nota que soma, para cada palavra da pergunta, o IDF (raridade na base) com o tf saturado (frequência no chunk) corrigido pelo tamanho do chunk; a caixa vermelha acima mostra que `E-4021` e `e4021` são palavras diferentes e zeram o casamento.
- *Ranking por palavras:* os chunks ordenados pela nota do BM25, que não tem teto e muda de escala conforme a pergunta.
- *Embedding da pergunta, cosseno com o índice e ranking por sentido:* o caminho da busca vetorial, que vira a pergunta em vetor, compara com o índice e ordena por cosseno; neste doc é um vetor de brinquedo, e não um modelo de embedding real.
- *Fusão: RRF ou linear:* a escolha de como juntar as duas listas; o RRF usa só as posições, e a combinação linear usa as notas depois de normalizá-las. Somar notas cruas mistura escalas (caixa vermelha acima), e o RRF descarta a confiança de cada nota e empata chunks com posições simétricas (caixa vermelha abaixo).
- *Top-k da lista fundida:* os `k` primeiros da lista única; neste exemplo, o chunk certo entra nos dois primeiros em 12 das 12 perguntas com o RRF, mas em primeiro só em 7.
- *Chunks no prompt:* os ids do top-k viram o texto que entra no prompt do modelo.

## Trade-offs e Armadilhas Comuns

- A escrita diferente do mesmo código zera o casamento. Com a pergunta "erro E-4021", o chunk certo ficou em 1º lugar (nota 3,482); com "erro e4021" e com "erro E 4021", em 4º, e o primeiro passou a ser o E-5003 com 1,402, sem nenhum erro ou aviso (esse teste foi feito só no lado do BM25; o vetor de brinquedo não foi medido com essa grafia). O BM25 só casa palavras iguais: o texto do índice e o da pergunta precisam passar pela mesma divisão em palavras, e códigos, siglas e nomes de produto pedem normalização na indexação e na consulta.
- Palavra rara não é palavra importante. O IDF premiou o "não" do E-5010 e deixou o chunk certo de "meu cartão não passou" em terceiro. Palavras comuns da língua entram na lista de stopwords, e a lista também precisa ser a mesma nos dois lados.
- Não some as notas cruas. No brinquedo, a nota do BM25 chegou a 7,925 e a do vetor não passou de 0,8876, então a soma direta deixou o BM25 decidir quase sozinho. Use o RRF (só posições) ou normalize cada lista antes de somar.
- O RRF só ordena por posição e perde a confiança de cada método: com duas listas, trocas de posição viram empates quase exatos. Ele serve para trazer o chunk certo para os primeiros `k`; para decidir o primeiro lugar, use a combinação linear ou uma etapa que leia pergunta e chunk juntos. A janela de fusão pequena demais também tira o chunk certo da conta (janela de 1: 5 de 12).
- Cada base nova gera dois índices para manter. A nota do BM25 depende de estatísticas da coleção (N, o número de chunks com cada palavra e o tamanho médio), então muda quando a base muda, e a vetorial exige recalcular os vetores ao trocar de modelo. Para uma base de poucos chunks, com perguntas só em linguagem natural e sem códigos nem nomes, a busca vetorial sozinha basta; do outro lado, se só se busca por código exato, a busca por palavras basta.
- A busca "full text" de um banco de dados não é necessariamente BM25. No PostgreSQL, `ts_rank` pontua pela frequência das palavras da consulta no texto, [[30]](https://www.postgresql.org/docs/current/textsearch-controls.html) e a documentação avisa que as funções de ranking não usam informação global, [[31]](https://www.postgresql.org/docs/current/textsearch-controls.html) como o IDF do BM25, que depende de toda a coleção. Confira o que o seu banco calcula antes de chamar de BM25.
- O exemplo é um brinquedo. O vetor é um léxico escrito à mão, o BM25 não reduz palavras à raiz, são 15 chunks e 12 perguntas, e os números mostram o mecanismo, não a qualidade de um modelo real. Em produção o vetor vem de um modelo de embedding, o BM25 de um motor de busca (como o Lucene), com tokenização e stopwords da língua, e o ganho se mede no seu conjunto de perguntas.

## Termos Novos

- **Busca híbrida** — técnica que roda mais de um método de busca (em geral a lexical, por palavras, e a vetorial) e junta os resultados numa só lista ordenada.
- **BM25** — *Best Matching 25*: função de ranking que dá a cada chunk uma nota pelas palavras da pergunta que ele contém, somando um peso por palavra.
- **Fusão** — passo que combina os rankings de métodos diferentes num único ranking.
- **Stopwords** — palavras muito comuns da língua ("o", "de", "que") que se descartam antes da busca por palavras porque não distinguem um chunk de outro.
- **IDF** — *inverse document frequency*: peso de uma palavra que cresce quando ela ocorre em poucos chunks da base.
- **Frequência do termo** — *term frequency* (tf): número de vezes que a palavra aparece no chunk.
- **Saturação** — comportamento em que a contribuição de uma palavra para a nota tem um teto, por mais vezes que ela se repita.
- **Parâmetro k1** — controla a rapidez com que a nota de uma palavra satura com a frequência do termo.
- **TF-IDF** — medida de quão importante uma palavra é para um documento numa coleção, da qual o BM25 é um refinamento.
- **Normalização por tamanho** — desconto que o BM25 dá à nota de chunks mais longos que a média.
- **Parâmetro b** — controla a normalização por tamanho, de 0 (desligada) a 1 (completa).
- **RRF** — *Reciprocal Rank Fusion*: fusão que soma 1 / (k + posição) de cada chunk em cada ranking e ignora as notas.
- **Janela de fusão** — quantidade de resultados que entram na fusão (no script deste doc, aplicada a cada lista).
- **Combinação linear** — fusão que soma as notas normalizadas dos métodos, cada uma multiplicada por um peso.
- **Normalização min-max** — escalar as notas de uma lista para a faixa de 0 a 1, subtraindo o menor valor e dividindo pela diferença entre o maior e o menor.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* A base de suporte de Marina tem códigos de erro como E-4021 e clientes que reescrevem a dúvida com outras palavras. Ela deve usar só a busca vetorial, só o BM25 ou os dois? E, se usar os dois, juntar as listas com RRF ou com combinação linear?

   *Resposta:* Os dois, porque no exemplo cada método acerta onde o outro erra: o BM25 acertou as 6 perguntas com termo exato (contra 3 da vetorial) e a vetorial acertou as 6 reescritas (contra 2 do BM25). Para o código, o BM25 pôs o E-4021 em 1º lugar e a vetorial, em 3º; para "quero desistir do plano Premium", o chunk certo ficou atrás de "Cobrança" e "Reembolso" no BM25. Na fusão, o ponto de partida é o RRF, que a Elastic recomenda pela simplicidade e pela resistência a escalas de nota incompatíveis. [[26]](https://www.elastic.co/what-is/hybrid-search) No brinquedo, o RRF deixou o chunk certo entre os 2 primeiros em 12 de 12 perguntas, mas em 1º só em 7, e a linear com min-max acertou 12 de 12 em 1º; como são só 12 perguntas, isso não prova que a linear vence, e a decisão final deve vir do golden set da própria base. O custo é manter dois índices.

2. *Pergunta (falha ou armadilha):* Um colega propõe somar direto a nota do BM25 com o cosseno e, na mesma mudança, indexar o código como `e4021` enquanto os clientes digitam `E-4021`. O que dá errado em cada decisão?

   *Resposta:* Somar notas cruas mistura escalas: as notas do BM25 podem não ter teto e as do cosseno ficam numa faixa fixa. [[18]](https://www.elastic.co/what-is/hybrid-search) No brinquedo, a melhor nota do BM25 variou de 2,519 a 7,925 e a do vetor, de 0,6129 a 0,8876, então o BM25 decide quase sozinho, e a soma crua errou o "meu cartão não passou" (11 de 12 em 1º). A solução é usar o RRF, que só olha posições, ou normalizar com min-max antes de somar. [[24]](https://www.elastic.co/what-is/hybrid-search) Já `e4021` e `E-4021` são palavras diferentes para o BM25: com "erro E-4021" o chunk certo ficou em 1º, e com "erro e4021" caiu para 4º, sem erro nem aviso. Índice e pergunta precisam passar pela mesma divisão em palavras, com normalização de códigos. O doc mediu esse efeito só no BM25.

3. *Pergunta (número, limite ou caso novo):* Um chunk fica em 1º lugar na lista do BM25 e em 3º na lista vetorial. Qual é a nota dele no RRF com k = 60, e como ela se compara com a de um chunk em 2º nas duas listas? O que isso diz sobre o RRF?

   *Resposta:* A nota do primeiro chunk é 1/61 + 1/63, cerca de 0,03227, e a do segundo é 1/62 + 1/62, cerca de 0,03226: um empate quase exato. O RRF soma `1 / (k + posição)` por lista e ignora as notas, usando só a posição. [[19]](https://www.elastic.co/what-is/hybrid-search) Por isso trocas de posição entre duas listas viram empates ou diferenças mínimas, e o método perde a confiança de cada lista. Ele serve para trazer o chunk certo para os primeiros `k`, mas decide mal o primeiro lugar: no exemplo, 12 de 12 entre os 2 primeiros e só 7 de 12 em 1º.

## Referências

1. Elastic. *What is hybrid search?*, seção What is hybrid search? (definição). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
2. Anthropic. *Introducing Contextual Retrieval*, seção A primer on RAG (BM25). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
3. Elastic. *What is hybrid search?*, seção How hybrid search works (fusão). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
4. Anthropic. *Introducing Contextual Retrieval*, seção A primer on RAG (embeddings e casamentos exatos). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
5. Anthropic. *Introducing Contextual Retrieval*, seção A primer on RAG (exemplo Error code TS-999). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
6. Connelly, S. (Elastic). *Practical BM25, Part 2*, seção The BM25 model (soma sobre os termos da pergunta). https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables (acesso em 2026-12-14).
7. Connelly, S. (Elastic). *Practical BM25, Part 2*, seção The BM25 model (IDF). https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables (acesso em 2026-12-14).
8. Apache Lucene. *BM25Similarity (Lucene 9.9.0)*, método idf. https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html (acesso em 2026-12-14).
9. Connelly, S. (Elastic). *Practical BM25, Part 2*, seção The BM25 model (termos raros). https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables (acesso em 2026-12-14).
10. Connelly, S. (Elastic). *Practical BM25, Part 2*, seção The BM25 model (k1 e saturação). https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables (acesso em 2026-12-14).
11. Apache Lucene. *BM25Similarity (Lucene 9.9.0)*, construtor com k1 e b. https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html (acesso em 2026-12-14).
12. Connelly, S. (Elastic). *Practical BM25, Part 3*, seção Explain API (fórmula do tfNorm). https://www.elastic.co/blog/practical-bm25-part-3-considerations-for-picking-b-and-k1-in-elasticsearch (acesso em 2026-12-14).
13. Apache Lucene. *BM25Similarity (Lucene 9.9.0)*, construtor com k1 e b (parâmetro b). https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html (acesso em 2026-12-14).
14. Apache Lucene. *BM25Similarity (Lucene 9.9.0)*, construtor padrão. https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html (acesso em 2026-12-14).
15. Connelly, S. (Elastic). *Practical BM25, Part 3*, seção Picking b and k1. https://www.elastic.co/blog/practical-bm25-part-3-considerations-for-picking-b-and-k1-in-elasticsearch (acesso em 2026-12-14).
16. Anthropic. *Introducing Contextual Retrieval*, seção A primer on RAG (BM25 e TF-IDF). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
17. Elastic. *What is hybrid search?*, seção Semantic search explained (limite do lexical). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
18. Elastic. *What is hybrid search?*, seção How hybrid search works (escalas das notas). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
19. Elastic. *What is hybrid search?*, seção Hybrid search with Elasticsearch (RRF ignora as notas). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
20. Microsoft. *Relevance scoring in hybrid search using Reciprocal Rank Fusion (RRF)*, seção How RRF ranking works (k = 60). https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking (acesso em 2026-12-14).
21. Microsoft. *Relevance scoring in hybrid search using Reciprocal Rank Fusion (RRF)*, parágrafo de abertura (rank recíproco). https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking (acesso em 2026-12-14).
22. Microsoft. *Relevance scoring in hybrid search using Reciprocal Rank Fusion (RRF)*, seção Weighted scores. https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking (acesso em 2026-12-14).
23. Elastic. *What is hybrid search?*, seção Going further (rank_window_size). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
24. Elastic. *What is hybrid search?*, seção Hybrid search with Elasticsearch (combinação linear e min-max). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
25. Elastic. *What is hybrid search?*, seção Hybrid search with Elasticsearch (ajuste dos pesos). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
26. Elastic. *What is hybrid search?*, seção Hybrid search with Elasticsearch (RRF como ponto de partida). https://www.elastic.co/what-is/hybrid-search (acesso em 2026-12-14).
27. Anthropic. *Introducing Contextual Retrieval*, seção A primer on RAG (fluxo com BM25 e embeddings). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
28. Anthropic. *Introducing Contextual Retrieval*, seção Performance improvements (embeddings contextualizados). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
29. Anthropic. *Introducing Contextual Retrieval*, seção Performance improvements (embeddings e BM25 contextualizados). https://www.anthropic.com/research/contextual-retrieval (acesso em 2026-12-14).
30. PostgreSQL. *Documentation, 12.3. Controlling Text Search*, seção Ranking Search Results (ts_rank). https://www.postgresql.org/docs/current/textsearch-controls.html (acesso em 2026-12-14).
31. PostgreSQL. *Documentation, 12.3. Controlling Text Search*, seção Ranking Search Results (informação global). https://www.postgresql.org/docs/current/textsearch-controls.html (acesso em 2026-12-14).
