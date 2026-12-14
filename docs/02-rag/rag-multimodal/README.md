---
status: verificado
etapas_criticas: [página do manual, texto extraído, legenda da figura, embedding multimodal, índice de texto, índice compartilhado, busca, imagem no prompt]
resumo_modulo: "Como colocar figuras (e áudio) no mesmo índice de busca de um RAG: transformar a figura em texto (OCR e legenda) ou indexá-la por um embedding multimodal num espaço compartilhado com o texto. Mostra num manual sintético quando só a figura responde, o que a legenda deixa de fora, o que o OCR acerta e o que a imagem custa em tokens e armazenamento."
revisar_em: 2027-06-12
---

# RAG multimodal

## Definição

**RAG multimodal** é o [RAG](../chunking/README.md) em que a base de conhecimento tem informação em mais de uma **modalidade** (o tipo de dado em que a informação está: texto, imagem, áudio, vídeo) e a busca precisa encontrar também o que só existe fora do texto. O motivo é que um documento comunica por texto, mas também por figuras, tabelas e layout, e os sistemas de busca costumam depender do texto extraído das páginas, o que os faz ter dificuldade de aproveitar as pistas visuais. [[1]](https://arxiv.org/html/2407.01449) Há duas estratégias principais. Na primeira, tudo vira texto antes de indexar: um **OCR** (*optical character recognition*, programa que lê as letras de uma imagem e devolve o texto) lê as letras, e uma **legenda de figura** (descrição em linguagem natural, escrita por uma pessoa ou por um **modelo de visão e linguagem**, ou VLM, modelo que recebe imagem e texto e escreve texto) descreve o resto, e o índice continua sendo só de texto. Na segunda, um **embedding multimodal** (um [embedding](../../01-fundamentos/embeddings/README.md) que um modelo calcula tanto para texto quanto para imagem) coloca os dois num **espaço compartilhado**, em que um texto e uma imagem sobre o mesmo assunto ficam próximos, e a [busca vetorial](../busca-vetorial/README.md) compara a pergunta, em texto, direto com as imagens. [[2]](https://arxiv.org/html/2103.00020)

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo, como o produto e o manual), agora indexa o manual em PDF do aspirador robô ZR-204 para o assistente de suporte. O texto das seis páginas já passa pelo [chunking](../chunking/README.md). Só que a página 3 diz apenas "consulte a figura 3 para o significado de cada cor", e quem pergunta "o que significa a luz vermelha piscando?" quer o que está desenhado na figura. Ela quer saber o que o índice precisa guardar para que a figura responda.

O exemplo é todo sintético e de brinquedo. Não há imagem nenhuma: cada uma das 3 figuras (o anel de luz, o interior do robô, a etiqueta de identificação) é descrita por quatro coisas escritas à mão, o texto que um OCR leria dentro dela, uma legenda curta, uma legenda mais rica (que omite um detalhe de propósito, como legendas geradas costumam fazer) e os pesos por conceito que o codificador de imagem do brinquedo "enxerga". As 8 perguntas têm um item certo marcado (um texto ou uma figura). Cinco estratégias disputam o mesmo ranking: A0 ignora as figuras, A1 indexa legenda curta mais OCR, A2 indexa legenda rica mais OCR, B usa um espaço compartilhado de 26 conceitos (o texto passa por um léxico fixo e a figura por pesos fixos) e A2+B funde os rankings de A2 e B por [RRF](../busca-hibrida-bm25/README.md). Em A, o texto vira vetor por hashing de palavras em 4096 dimensões (cada palavra cai numa posição do vetor por uma função de hash), sem modelo de embedding. O que o modelo recebe no prompt, no caso de A, é só o texto indexado do item; no caso de B, é o item original, texto ou figura.

```python
def ranking_texto(pergunta, modo):  # estratégia A: tudo vira texto
    itens = itens_texto(modo)  # páginas + (legenda + OCR) de cada figura
    q = vetor_texto(pergunta)
    return sorted((cos(q, vetor_texto(t)), i) for i, t in itens.items()), itens


def ranking_b(pergunta):  # estratégia B: espaço de conceitos compartilhado
    q = codificar_texto_b(pergunta)  # texto -> conceitos, pelo léxico
    itens = {i: codificar_texto_b(t) for i, t in TEXTOS.items()}
    itens.update({i: vetor_conceitos(f['visual']) for i, f in FIGURAS.items()})  # imagem -> conceitos
    return sorted(((cos(q, v), i) for i, v in itens.items()), reverse=True)
```

Executado em 2026-12-14 com Python 3.12 (imagem `python:3.12-slim`), só biblioteca padrão, num container de 256 MB, 1 CPU, 64 processos e sem rede, em 3,5 s. Cada célula traz o item que ficou em primeiro lugar e uma marca: ✓ quando é o item certo e a **evidência no prompt** está lá (o texto que o modelo recebe contém o fato de que a resposta precisa), ~ quando é o item certo mas o texto indexado não contém o fato, e ✗ quando é outro item. Em B, uma pontuação zero conta como nada encontrado.

| Pergunta | Item certo | A0 | A1 | A2 | B | A2+B |
| --- | --- | --- | --- | --- | --- | --- |
| Onde encosto a base de carregamento? | T1 | T1 ✓ | T1 ✓ | T1 ✓ | T1 ✓ | T1 ✓ |
| Quanto tempo carrego antes do primeiro uso? | T2 | T2 ✓ | T2 ✓ | T2 ✓ | T2 ✓ | T2 ✓ |
| O que significa a luz vermelha piscando? | F3 | T3 ✗ | F3 ~ | F3 ✓ | F3 ✓ | F3 ✓ |
| O que significa a luz branca girando? | F3 | T3 ✗ | F3 ~ | T3 ✗ | F3 ✓ | F3 ✓ |
| Onde fica o filtro dentro do robô? | F4 | T3 ✗ | F3 ✗ | F4 ✓ | F4 ✓ | F4 ✓ |
| Qual a autonomia da bateria? | T5 | T5 ✓ | T5 ✓ | T5 ✓ | T5 ✓ | T5 ✓ |
| Qual a tensão do robô, 127 V ou 220 V? | F6 | T3 ✗ | F6 ✓ | F6 ✓ | F3 ✗ | F6 ✓ |
| De quanto em quanto tempo troco o filtro? | T4 | T4 ✓ | T4 ✓ | T4 ✓ | T4 ✓ | T4 ✓ |

| Estratégia | Item certo em 1º | Evidência no prompt | Item certo nos 3 primeiros |
| --- | --- | --- | --- |
| A0, sem figuras | 4 de 8 | 4 de 8 | 4 de 8 |
| A1, legenda curta e OCR | 7 de 8 | 5 de 8 | 8 de 8 |
| A2, legenda rica e OCR | 7 de 8 | 7 de 8 | 8 de 8 |
| B, espaço compartilhado | 7 de 8 | 7 de 8 | 7 de 8 |
| A2+B, fusão por RRF | 8 de 8 | 8 de 8 | 8 de 8 |

Com oito perguntas e vetores escritos à mão, estes números mostram o mecanismo e não medem qual estratégia é melhor. Marina fica com três dúvidas: por que o item certo em primeiro lugar não bastou em A1, o que decide entre a legenda e o embedding multimodal, e quanto custa colocar a imagem no prompt.

## Como Funciona na Prática

O ponto de partida é A0, o índice que Marina já tinha. Ele acerta 4 das 8 perguntas, e são as quatro cuja resposta está no texto. Nas outras, a figura não existe para a busca: na pergunta da luz vermelha, o vencedor foi a página 3, que só diz "consulte a figura 3". Isso é o problema que o paper do ColPali descreve: a busca olha o texto que extraiu das páginas e tem dificuldade de aproveitar as pistas visuais. [[1]](https://arxiv.org/html/2407.01449) O mesmo paper conta que indexar um PDF tem vários passos (extrair palavras com um leitor de PDF ou OCR, detectar o layout, dividir em chunks e, em alguns casos, descrever os elementos visuais em uma legenda) [[3]](https://arxiv.org/html/2407.01449) e que, nos testes dos autores, melhorar essa pipeline rendeu muito mais do que trocar o modelo de embedding de texto. [[4]](https://arxiv.org/html/2407.01449) O gargalo, portanto, está em quão bem a figura chega ao índice.

A primeira estratégia é a de A1 e A2: transformar a figura em texto. O OCR resolve o que é letra dentro da imagem. A etiqueta traz "ZR-204 SN-48213 220 V", e foi só por esse texto que A1 e A2 acharam a pergunta da tensão, que A0 errou. A legenda resolve o que é desenho, e aqui entra a lição mais importante do exemplo: achar o item certo não é ter a resposta. Em A1, a figura 3 ficou em primeiro lugar nas perguntas das luzes (pontuação 0,224, contra 0,139 da página de texto), mas a legenda era "anel de luz do robô", sem cor nenhuma. O ranking fez o trabalho dele e o modelo continuaria sem saber o que o vermelho significa. Por isso a coluna "evidência no prompt" cai para 5 de 8, enquanto "item certo em 1º" fica em 7 de 8. Em A2 a legenda cita o vermelho piscando, e a pergunta da luz vermelha passa a ser respondida. A pergunta da luz branca girando continua errada, porque a legenda rica deixou esse estado de fora: o primeiro lugar foi para a página 3 (0,139, contra 0,115 da legenda da figura), e mesmo que fosse a figura, o texto dela não traz o branco. Quem decide o que a figura responde é a legenda, escrita na hora da indexação, sem saber as perguntas que virão.

Essa estratégia tem custo de indexação. No benchmark do ColPali, uma pipeline que roda detecção de layout, OCR e legenda por um VLM gastou, por página, 0,81 s, 2,67 s e 3,71 s, num total de 7,22 s numa máquina com GPU NVIDIA L4, contra 0,39 s do ColPali, que não faz essas etapas. [[6]](https://arxiv.org/html/2407.01449) A legenda dessa pipeline vinha de um VLM proprietário. [[25]](https://arxiv.org/html/2407.01449) Por isso o tempo dela depende desse modelo. São medidas de um benchmark e de uma configuração, e mudam com o modelo e o hardware. O mesmo paper conta que o melhor resultado entre as pipelines de texto vinha de juntar o parser com informação visual, por legenda ou por OCR dos elementos visuais. [[5]](https://arxiv.org/html/2407.01449)

A segunda estratégia, a de B, não passa a figura por texto nenhum: ela vira um vetor no mesmo espaço do texto. O CLIP, modelo clássico dessa ideia, treina um codificador de imagem e um de texto juntos, para que o vetor de cada imagem fique perto do vetor de sua descrição. [[2]](https://arxiv.org/html/2103.00020) É um **treino contrastivo**: dado um lote de N pares (imagem, texto), o modelo aprende a prever quais dos N×N pareamentos possíveis são os verdadeiros, aproximando os pares certos e afastando os errados. [[7]](https://arxiv.org/html/2103.00020) Os autores usaram 400 milhões de pares coletados da internet. [[8]](https://arxiv.org/html/2103.00020) No brinquedo de Marina não há treino: o léxico e os pesos das figuras foram escritos por mim, e o resultado depende de como os escrevi. Mesmo assim o mecanismo aparece. A pergunta da luz branca girando, que A2 errou, foi para a figura 3 com pontuação 0,770 (a página de texto ficou com 0,577), porque o vetor da imagem carrega o branco e nenhuma legenda precisou mencioná-lo. A pergunta do filtro foi para a figura 4 (0,886).

B falhou numa pergunta, e a falha é a imagem do que a legenda e o OCR fazem melhor: a pergunta da tensão. O codificador de imagem do brinquedo só representa o que lhe dei, "isto é uma etiqueta", e não lê "220 V". Todas as pontuações foram zero, ou seja, B não achou nada. Num modelo real, ler texto dentro da imagem depende do que o modelo viu no treino: o CLIP lê bem texto renderizado digitalmente, comum nos dados de treino, [[14]](https://arxiv.org/html/2103.00020) mas acertou só 88% dos dígitos manuscritos do conjunto MNIST. [[13]](https://arxiv.org/html/2103.00020) A leitura do exemplo é que códigos, números de série e valores exatos favorecem o OCR, e cores, posições e formas favorecem o embedding de imagem. É uma leitura do brinquedo e não uma regra: o ColPali, treinado para páginas de documentos, mostrou num exemplo do paper forte capacidade de ler letras. [[24]](https://arxiv.org/html/2407.01449)

Os dois lados se combinam. A2+B fundiu os rankings por RRF (o mesmo método do card de [busca híbrida](../busca-hibrida-bm25/README.md)) e acertou as 8, cada lado cobrindo o ponto cego do outro. Dois avisos: na pergunta da luz branca a fusão empatou a figura e a página em 0,03252 e o desempate foi pela ordem do identificador, o que é sorte do brinquedo, e a conclusão "híbrido é melhor" vem de oito perguntas. Os resultados do ColPali apontam outra direção para modelos reais: os modelos contrastivos de visão e linguagem testados (do tipo CLIP) ficaram atrás das pipelines de texto usadas como referência. [[15]](https://arxiv.org/html/2407.01449) Só um conjunto de perguntas com resposta marcada, sobre os documentos de Marina, diz qual estratégia serve para ela.

O próprio ColPali é uma terceira variante. Em vez de um vetor por figura, ele indexa a imagem da página inteira [[16]](https://arxiv.org/html/2407.01449) e guarda um vetor para cada pedaço da imagem, [[17]](https://arxiv.org/html/2407.01449) comparando-os com os vetores da pergunta por **interação tardia** (cada vetor da pergunta procura o vetor de página mais parecido, e as notas somam). [[23]](https://arxiv.org/html/2407.01449) O desempenho foi melhor que o das pipelines baseadas em parser e legenda no benchmark dos autores. [[20]](https://arxiv.org/html/2407.01449) O preço é armazenamento: o método guarda um vetor por pedaço de imagem, [[18]](https://arxiv.org/html/2407.01449) o que dá 257,5 KB por página no teste do paper, contra 8,6 KB do BGE-M3 (cerca de 30 vezes mais, antes de qualquer compressão). [[19]](https://arxiv.org/html/2407.01449)

Falta o outro custo, o de a imagem chegar ao prompt, que só existe em B (e na variante do ColPali), porque em A o modelo lê texto. O que segue é comportamento específico de um fornecedor, a API de visão da Anthropic, e vale só para ela, com números sujeitos a mudança (acesso em 2026-12-14). Lá a imagem é lida em blocos de 28×28 pixels, cada um chamado de **token visual**, [[9]](https://platform.claude.com/docs/en/build-with-claude/vision) e custa ⌈largura/28⌉ × ⌈altura/28⌉ tokens visuais. [[10]](https://platform.claude.com/docs/en/build-with-claude/vision) Uma figura de 800 × 600 pixels (tamanho que supus) custa 29 × 22 = 638 tokens visuais, contra as 23 palavras da legenda rica da figura 3. Uma página inteira de 1000 × 1400 pixels daria 36 × 50 = 1800 pela fórmula, mas o nível padrão (modelos anteriores ao Claude 4.7) tem teto de 1.568 tokens visuais (o de alta resolução, de modelos mais novos, chega a 4.784), e imagens acima do teto são reduzidas antes do processamento, [[11]](https://platform.claude.com/docs/en/build-with-claude/vision) o que pode deixar letra miúda menos legível. O fornecedor também avisa que o modelo pode errar em imagens de baixa qualidade, giradas ou muito pequenas. [[12]](https://platform.claude.com/docs/en/build-with-claude/vision) Em B, além disso, o modelo que gera a resposta precisa ser multimodal: a conta de "evidência no prompt" de B no exemplo assume que ele sabe ler a figura.

Áudio e vídeo seguem a primeira estratégia. A **transcrição** (conversão da fala em texto) do Whisper trabalha em janelas de 30 segundos e não consome áudio mais longo de uma vez; [[21]](https://arxiv.org/html/2212.04356) para áudios longos, o método transcreve segmentos consecutivos e desloca a janela segundo os timestamps que o próprio modelo prevê. [[22]](https://arxiv.org/html/2212.04356) A transcrição é texto e entra no mesmo [chunking](../chunking/README.md), e guardar o tempo de início e fim de cada chunk como metadado do ponto (como no [vector database](../vector-database/README.md)) permite que a [citação](../citacoes/README.md) aponte para o minuto do áudio. Um vídeo pode virar texto por legendas de quadros com tempo, que é a estratégia A aplicada a cada quadro; essa extensão é deste doc e não foi testada aqui.

O exemplo simplificou muito. Não há imagem, OCR nem modelo: as figuras são descrições escritas à mão, as legendas foram redigidas por mim (a rica omite o branco de propósito) e os vetores do espaço compartilhado são conceitos fixos e não um modelo treinado. Os desempates por identificador e as 8 perguntas tornam os percentuais ilustrativos. Em produção mudariam o modelo multimodal real (e sua qualidade ao ler letras e detalhes), o custo em tokens e armazenamento das imagens, a latência de indexar e consultar e a necessidade de medir tudo com perguntas reais.

## Diagrama

![Duas rotas para a figura chegar ao índice: virar texto (OCR e legenda) ou virar vetor num espaço compartilhado, e o que cada uma entrega ao prompt](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Página do manual:* a entrada, com o texto de cada página e as figuras, como as 6 páginas e 3 figuras do ZR-204.
- *Texto extraído:* o OCR lê as letras; é o que acha "220 V" dentro da etiqueta, e deixa a figura sem descrição.
- *Legenda da figura:* o VLM descreve o desenho e o índice passa a conhecer a figura, só que com o que a legenda decidiu contar, e a luz branca ficou de fora.
- *Embedding multimodal:* a figura (e o texto) viram vetores comparáveis, sem passar por legenda; não depende do que a legenda disse, mas pode não ler letras.
- *Índice de texto:* guarda os vetores de texto de páginas, legendas e OCR (estratégia A).
- *Índice compartilhado:* guarda vetores de texto e de imagem no mesmo espaço (estratégia B).
- *Busca:* a pergunta, sempre em texto, é comparada com o índice; em A devolve o texto indexado e em B pode devolver a figura.
- *Imagem no prompt:* em B a figura original vai ao modelo e custa tokens visuais, de 638 para uma figura de 800 × 600 na API do exemplo.

## Trade-offs e Armadilhas Comuns

Antes de tudo, nem todo manual precisa disso. Se as figuras são decorativas ou o texto já diz o que elas mostram, o índice de texto de Marina basta e o custo de legenda, imagem e armazenamento não se paga. Também não compensa quando são poucas figuras: uma legenda escrita uma vez, à mão, pode bastar e evita o segundo índice e o custo de tokens visuais.

- *Item certo não é evidência no prompt.* Em A1 a figura certa ficou em primeiro lugar em 7 das 8 perguntas, mas só em 5 o texto indexado trazia o fato. Meça as duas coisas.
- *Legenda genérica deixa a figura sem resposta.* "Anel de luz do robô" faz a figura ser achada, e nada mais. A legenda precisa dizer o que o leitor vai querer saber.
- *Legenda omite detalhes.* A2 respondeu a luz vermelha e errou a branca, porque a legenda não a citou. Uma legenda gerada por VLM também escolhe o que contar, sem conhecer as perguntas.
- *Texto dentro da imagem pede OCR.* No brinquedo, B zerou na pergunta da tensão. Num modelo real, ler letras depende do treino: o CLIP lê texto digital melhor que dígitos manuscritos. [[13]](https://arxiv.org/html/2103.00020)
- *A imagem custa tokens e é reduzida.* Uma figura de 800 × 600 custou 638 tokens visuais na API de exemplo, e imagens acima do teto são reduzidas, o que pode deixar a letra pequena menos legível. [[11]](https://platform.claude.com/docs/en/build-with-claude/vision)
- *O armazenamento cresce.* Indexar a página inteira por pedaços custa cerca de 30 vezes mais por página do que o BGE-M3, o embedding de texto do paper (257,5 KB contra 8,6 KB por página, sem compressão). [[19]](https://arxiv.org/html/2407.01449)
- *Brinquedo não decide.* O espaço compartilhado do exemplo foi escrito à mão e só mostra o mecanismo. Para escolher, monte as perguntas reais e meça cada estratégia nos documentos da sua base.

## Termos Novos

- **RAG multimodal** — RAG cuja base de conhecimento inclui informação em outras modalidades além do texto (figuras, áudio, vídeo) e cuja busca precisa encontrá-la.
- **Modalidade** — Tipo de dado em que uma informação está: texto, imagem, áudio ou vídeo.
- **OCR** — *Optical character recognition*: programa que lê as letras de uma imagem e devolve o texto.
- **Legenda de figura** — Descrição em linguagem natural de uma figura, escrita por uma pessoa ou por um modelo, que permite indexá-la como texto.
- **Modelo de visão e linguagem** — Modelo (VLM) que recebe imagem e texto e escreve texto; usado para gerar legendas e para responder perguntas sobre imagens.
- **Embedding multimodal** — Embedding que um mesmo modelo, ou par de modelos treinados juntos, calcula para texto e para imagem, de modo que os vetores sejam comparáveis.
- **Espaço compartilhado** — Espaço vetorial em que textos e imagens de mesmo assunto ficam próximos, de modo que uma pergunta em texto pode buscar imagens.
- **Treino contrastivo** — Treino em que o modelo aproxima os vetores dos pares que se correspondem (imagem e sua descrição) e afasta os dos pares que não se correspondem.
- **Evidência no prompt** — Neste doc, a condição de o texto que vai ao modelo conter o fato de que a resposta precisa, além de o item certo ter sido achado.
- **Interação tardia** — Comparação em que cada vetor da pergunta procura o vetor mais parecido da página e as notas somam, em vez de comparar um único vetor por página.
- **Token visual** — Unidade em que a API do fornecedor do exemplo conta uma imagem: cada bloco de 28 × 28 pixels vale um, e o custo da imagem é o número de blocos.
- **Transcrição** — Conversão da fala de um áudio em texto, que depois entra no mesmo fluxo de chunking e busca.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina precisa escolher como indexar as figuras do manual: transformar a figura em texto (OCR e legenda) ou usar um embedding multimodal num espaço compartilhado. O que cada estratégia acerta e erra no exemplo, e como ela deve decidir qual usar?

   *Resposta:* A estratégia de texto acerta o que é letra e o que a legenda conta: o OCR achou "220 V" na etiqueta, então A1 e A2 responderam a pergunta da tensão, que A0 (sem figuras) errou, e a legenda rica de A2 respondeu a luz vermelha. Só que a legenda decide o que contar na hora em que é escrita, e a de A2 deixou a luz branca de fora, então A2 errou essa pergunta. O embedding multimodal (B) acertou a luz branca (figura 3, pontuação 0,770) e o filtro, porque o vetor da imagem carrega o que a legenda omitiu, mas errou a tensão, porque o codificador do brinquedo não lê "220 V". Para decidir, o brinquedo não escolhe: Marina deve montar perguntas reais, com resposta marcada, sobre os documentos dela e medir cada estratégia, até porque no benchmark do ColPali os modelos contrastivos ficaram atrás das pipelines de texto de referência. [[15]](https://arxiv.org/html/2407.01449) A fusão por RRF (A2+B) acertou as 8, mas vem de só oito perguntas; e, se as figuras são decorativas ou poucas, o índice de texto ou uma legenda escrita à mão pode bastar.

2. *Pergunta (falha ou armadilha):* Em A1 (legenda curta e OCR), a figura 3 ficou em primeiro lugar nas duas perguntas sobre as luzes, mas só 5 das 8 perguntas tinham evidência no prompt. Por que achar o item certo não bastou, e o que isso ensina sobre como medir?

   *Resposta:* A busca fez o trabalho dela: a figura 3 ficou em primeiro, com 0,224 contra 0,139 da página de texto. O problema é que a legenda era só "anel de luz do robô", sem cor nenhuma, e em A o modelo recebe no prompt apenas o texto indexado, então continuaria sem saber o que o vermelho significa. Por isso "item certo em 1º" fica em 7 de 8 enquanto "evidência no prompt" cai para 5 de 8. Quem decide o que a figura responde é a legenda, escrita na indexação sem conhecer as perguntas, e por isso é preciso medir as duas coisas separadamente: se o item certo ficou em primeiro e se o texto que vai ao modelo contém o fato de que a resposta precisa.

3. *Pergunta (número ou caso novo):* Marina quer mandar ao modelo, como imagem, uma figura de 1200 × 800 pixels, na API de visão de exemplo do doc. Quantos tokens visuais isso custa, a imagem seria reduzida pelo teto do nível padrão e como isso se compara a uma legenda?

   *Resposta:* A fórmula é ⌈largura/28⌉ × ⌈altura/28⌉, [[10]](https://platform.claude.com/docs/en/build-with-claude/vision) então 1200 × 800 dá 43 × 29 = 1.247 tokens visuais. Isso fica abaixo do teto de 1.568 do nível padrão (modelos anteriores ao Claude 4.7), então a imagem não seria reduzida; só as acima do teto são, o que poderia deixar letra miúda menos legível. [[11]](https://platform.claude.com/docs/en/build-with-claude/vision) Como referência, a figura de 800 × 600 custou 638 tokens visuais, contra as 23 palavras da legenda rica da figura 3, e a de 1200 × 800 custa quase o dobro disso; a legenda continua mais barata, embora o doc compare em palavras e não em tokens. Os números valem só para a API do exemplo e estão sujeitos a mudança (acesso em 2026-12-14).

## Referências

1. Faysse, M. et al. *ColPali: Efficient Document Retrieval with Vision Language Models*, resumo (busca dependente do texto extraído). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
2. Radford, A. et al. *Learning Transferable Visual Models From Natural Language Supervision*, seção 2.3 (espaço de embedding multimodal). https://arxiv.org/html/2103.00020 (acesso em 2026-12-14).
3. Faysse, M. et al. *ColPali*, seção 1 (passos da indexação de um PDF, incluindo legenda). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
4. Faysse, M. et al. *ColPali*, seção 1 (pipeline de ingestão pesa mais que o modelo de embedding). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
5. Faysse, M. et al. *ColPali*, seção 3.2, parágrafo Results (melhor resultado das pipelines de texto). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
6. Faysse, M. et al. *ColPali*, apêndice B.4, Tabela 5 (latência de indexação por página). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
7. Radford, A. et al. *Learning Transferable Visual Models From Natural Language Supervision*, seção 2.3 (objetivo contrastivo). https://arxiv.org/html/2103.00020 (acesso em 2026-12-14).
8. Radford, A. et al. *Learning Transferable Visual Models From Natural Language Supervision*, resumo (400 milhões de pares). https://arxiv.org/html/2103.00020 (acesso em 2026-12-14).
9. Anthropic. *Vision*, seção Resolution and token cost (blocos e token visual). https://platform.claude.com/docs/en/build-with-claude/vision (acesso em 2026-12-14).
10. Anthropic. *Vision*, seção Resolution and token cost (fórmula do custo). https://platform.claude.com/docs/en/build-with-claude/vision (acesso em 2026-12-14).
11. Anthropic. *Vision*, seção Resolution and token cost e Image quality guidance (tetos por nível, redução de imagens grandes e legibilidade). https://platform.claude.com/docs/en/build-with-claude/vision (acesso em 2026-12-14).
12. Anthropic. *Vision*, seção Limitations (imagens de baixa qualidade ou muito pequenas). https://platform.claude.com/docs/en/build-with-claude/vision (acesso em 2026-12-14).
13. Radford, A. et al. *Learning Transferable Visual Models From Natural Language Supervision*, seção 6 (88% nos dígitos manuscritos do MNIST). https://arxiv.org/html/2103.00020 (acesso em 2026-12-14).
14. Radford, A. et al. *Learning Transferable Visual Models From Natural Language Supervision*, seção 6 (texto renderizado digitalmente). https://arxiv.org/html/2103.00020 (acesso em 2026-12-14).
15. Faysse, M. et al. *ColPali*, seção 3.2, parágrafo Results (modelos contrastivos ficam atrás). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
16. Faysse, M. et al. *ColPali*, resumo (embedding direto da imagem da página). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
17. Faysse, M. et al. *ColPali*, seção 5.1, parágrafo ColPali (um vetor por pedaço de imagem). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
18. Faysse, M. et al. *ColPali*, seção 5.2 (armazenamento, um vetor por pedaço de imagem). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
19. Faysse, M. et al. *ColPali*, apêndice B.3, Tabela 4 (tamanho dos embeddings por página: 257,5 KB contra 8,6 KB). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
20. Faysse, M. et al. *ColPali*, seção 5.1, parágrafo ColPali (desempenho frente às pipelines com legenda). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
21. Radford, A. et al. *Robust Speech Recognition via Large-Scale Weak Supervision*, seção 3.8 (janelas de 30 segundos). https://arxiv.org/html/2212.04356 (acesso em 2026-12-14).
22. Radford, A. et al. *Robust Speech Recognition via Large-Scale Weak Supervision*, seção 3.8 (transcrição de áudio longo por janelas deslocadas). https://arxiv.org/html/2212.04356 (acesso em 2026-12-14).
23. Faysse, M. et al. *ColPali*, seção 4.1, parágrafo Late Interaction (soma dos máximos por vetor da pergunta). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
24. Faysse, M. et al. *ColPali*, seção 5.3 (capacidade de ler letras). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
25. Faysse, M. et al. *ColPali*, seção 3.2, parágrafo Unstructured + X (legenda por um VLM proprietário). https://arxiv.org/html/2407.01449 (acesso em 2026-12-14).
