---
status: verificado
etapas_criticas: [texto, tokenizador, tokens, modelo, contagem]
resumo_modulo: "Unidade em que o modelo lê, gera e cobra texto. Entender tokens explica custo, limites e por que o mesmo texto 'pesa' diferente em cada modelo."
revisar_em: 2027-06-10
---

# Tokens

## Definição

Um **token** é a unidade de texto com que um modelo de linguagem trabalha: um pedaço (uma palavra inteira, parte de uma palavra, um sinal de pontuação ou um espaço) que o modelo lê na entrada e gera na saída, e cuja contagem serve para controlar custos e limites de uso. [[8]](https://platform.claude.com/docs/en/build-with-claude/token-counting) Quem transforma texto em tokens é o **tokenizador**, um programa que converte o texto numa lista de números (os ids dos tokens) e converte de volta. Para isso ele consulta o **vocabulário**, a tabela fixa de todos os tokens que conhece, cada um com seu id. O modelo não vê texto como nós: ele só vê a sequência de números. [[1]](https://github.com/openai/tiktoken)

## Exemplo Real

Marina é desenvolvedora numa loja virtual (cenário ilustrativo) e vai pôr um modelo de linguagem para classificar os tickets do suporte. Antes de pedir orçamento, ela precisa estimar quanto texto vai passar pelo modelo. A regra de bolso parece segura: uma palavra, um token. Então ela só precisa contar palavras.

Por desconfiança, Marina testa a regra com uma frase real de ticket, usando a biblioteca `tiktoken` (versão 0.14.0, executada em 2026-12-12):

```python
import tiktoken

frase = 'O cliente quer cancelar a assinatura e receber o reembolso.'
print(len(frase.split()), 'palavras')
for nome in ('cl100k_base', 'o200k_base'):
    print(nome, len(tiktoken.get_encoding(nome).encode(frase)), 'tokens')

# 10 palavras
# cl100k_base 17 tokens
# o200k_base 12 tokens
```

Dez palavras viraram 17 tokens num tokenizador e 12 em outro. Os tokens reais ficam 70% acima da contagem de palavras num caso e 20% no outro, para o mesmo texto. Em escala, o estrago é grande: um lote de 1 milhão de tickets de 500 palavras seria orçado em 500 milhões de tokens, mas chegaria a 850 milhões no primeiro caso (conta linear, só para dar a ordem de grandeza). Marina fica com duas perguntas: por que a conta não fecha e como contar do jeito certo.

## Como Funciona na Prática

O primeiro palpite de Marina, dar um número a cada palavra, é o que qualquer pessoa tentaria. Só que o texto real não cabe numa lista de palavras: tem nomes de produto, erros de digitação, códigos como `PEP-8`, palavras compostas. Modelos de tradução, por exemplo, trabalham com um vocabulário fixo, mas o problema que enfrentam tem vocabulário aberto: sempre aparece uma palavra que não estava na tabela. [[2]](https://arxiv.org/html/1508.07909) O outro extremo, um número por letra, cobriria qualquer texto, mas cada frase viraria uma sequência longa demais.

O caminho do meio são as subpalavras. Pedaços frequentes ganham um token só, e palavras raras são montadas com vários pedaços. A proposta de Sennrich e colegas foi justamente codificar palavras raras e desconhecidas como sequências de subpalavras. [[3]](https://arxiv.org/html/1508.07909) Para escolher quais pedaços entram na tabela, eles adaptaram o **BPE** (*byte pair encoding*), um algoritmo de compressão que começa com símbolos individuais e vai juntando o par mais frequente do texto de treino, até o vocabulário atingir o tamanho desejado. [[4]](https://arxiv.org/html/1508.07909)

É esse BPE que está por trás do `tiktoken`, e as propriedades dele explicam o que Marina viu. A conversão é reversível e sem perdas (dá para recuperar o texto original) e funciona em qualquer texto, mesmo fora dos dados de treino. Também comprime: na prática, cada token vale cerca de 4 bytes em média. [[5]](https://github.com/openai/tiktoken) E tenta deixar o modelo enxergar subpalavras comuns, como separar *encoding* em "encod" e "ing". [[6]](https://github.com/openai/tiktoken) No código de Marina isso aparece assim:

```python
enc = tiktoken.get_encoding('o200k_base')
for texto in ('Tokenização', '2026-12-12'):
    print(texto, [enc.decode([i]) for i in enc.encode(texto)])

# Tokenização ['Token', 'ização']
# 2026-12-12 ['202', '6', '-', '12', '-', '12']
```

Uma palavra comum vira dois tokens, e uma data curta vira seis. Palavras não são a unidade; os pedaços são. Isso responde à primeira pergunta de Marina: a estimativa por palavras só funciona quando todas as palavras do texto por acaso viram um token cada.

A segunda parte do mistério, 17 contra 12, vem do fato de que cada tokenizador tem seu próprio vocabulário e suas regras. Esse par vocabulário mais regras recebe um nome, o **encoding**: `cl100k_base` e `o200k_base` são dois encodings diferentes, e o mesmo texto pode ter tamanhos diferentes em cada um. Mesmo dentro de um fornecedor a diferença aparece entre gerações de modelos: a documentação da Anthropic avisa que os modelos a partir do Claude 4.7 usam um tokenizador novo, que gera cerca de 30% mais tokens para o mesmo texto do que os modelos anteriores. [[7]](https://platform.claude.com/docs/en/build-with-claude/token-counting)

A conclusão prática de Marina é parar de estimar e passar a contar, com o tokenizador do modelo que vai usar. A Anthropic, por exemplo, oferece justamente isso: contar os tokens de uma mensagem antes de enviá-la, para gerenciar limites de requisição e custos, escolher entre modelos e ajustar o tamanho do prompt. [[8]](https://platform.claude.com/docs/en/build-with-claude/token-counting) Com a contagem certa na mão, a pergunta do orçamento, que começou como "quantas palavras?", vira "quantos tokens, neste modelo?".

## Diagrama

![Fluxo do texto até a contagem de tokens: o tokenizador consulta o vocabulário, gera os ids, o modelo os lê e a contagem define custo e limites](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

Lendo da esquerda para a direita, o desenho segue o caminho do texto de Marina:

- *Texto:* a frase do ticket entra crua, e o modelo não consegue lê-la assim.
- *Tokenizador:* quebra o texto em pedaços consultando o vocabulário do encoding escolhido (a caixa amarela embaixo, a decisão que muda a contagem).
- *Tokens (ids):* a lista de números que sai do tokenizador, a única coisa que o modelo recebe.
- *Modelo:* lê os ids e gera novos ids, que viram a resposta em texto.
- *Contagem de tokens:* o total de ids de entrada e saída, que define custo e limites (caixa vermelha) e que Marina precisa medir com o tokenizador do modelo que vai usar.

## Trade-offs e Armadilhas Comuns

Voltando à planilha de Marina, três armadilhas valem anotação.

- Contar palavras serve, no máximo, como ordem de grandeza. A diferença de 20% a 70% do exemplo cresce com o volume, e a razão entre palavras e tokens varia com o texto (no exemplo, a data de seis tokens fragmentou bem mais que a palavra comum de dois). Meça com o tokenizador do modelo em vez de assumir uma razão fixa.
- A contagem vale para um modelo, não para todos. Se Marina trocar de modelo ou de fornecedor, precisa recontar: a própria Anthropic recomenda recontar os prompts com o modelo que vai usar, porque o tokenizador mudou. [[7]](https://platform.claude.com/docs/en/build-with-claude/token-counting) Esse número é de um fornecedor e pode mudar.
- A contagem do provedor também é uma estimativa e tem limites próprios. A documentação diz que o valor pode divergir um pouco do real [[9]](https://platform.claude.com/docs/en/build-with-claude/token-counting) e que a contagem é gratuita, mas sujeita a limite de requisições por minuto conforme o nível de uso. [[10]](https://platform.claude.com/docs/en/build-with-claude/token-counting) Reserve uma margem de segurança ao encaixar prompts num limite e, para contar offline, use a biblioteca do tokenizador do fornecedor (como o `tiktoken`, para modelos da OpenAI).

## Termos Novos

- **Token** — pedaço de texto (palavra, subpalavra ou símbolo) que o modelo lê e gera, e que a API conta e cobra.
- **Tokenizador** — programa que converte texto em uma lista de ids de tokens e converte de volta.
- **Vocabulário** — tabela fixa de todos os tokens que um tokenizador conhece, cada um com seu id numérico.
- **BPE** — *byte pair encoding*: algoritmo que monta o vocabulário juntando os pares de símbolos mais frequentes do texto de treino.
- **Encoding** — nome de um par vocabulário + regras de tokenização, como `cl100k_base` ou `o200k_base`.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina precisa orçar o processamento de 1 milhão de tickets de suporte. Ela pode multiplicar o número de palavras por um fator fixo ou contar os tokens com o tokenizador do modelo escolhido. Qual opção recomendar, por quê, e quando a estimativa por palavras ainda serve?

   *Resposta:* Contar com o tokenizador do modelo escolhido. A regra "uma palavra, um token" falhou no exemplo: 10 palavras viraram 17 tokens num encoding e 12 em outro, entre 20% e 70% acima da contagem de palavras. Em 1 milhão de tickets de 500 palavras, isso leva o orçamento de 500 milhões para 850 milhões de tokens. A razão também varia com o texto (a palavra comum virou 2 tokens e a data curta virou 6). A estimativa por palavras serve, no máximo, como ordem de grandeza.

2. *Pergunta (falha ou armadilha):* Marina contou os tokens dos prompts com o tokenizador do modelo A. Três meses depois a empresa migra para um modelo mais novo do mesmo fornecedor, o volume de tickets é o mesmo e a fatura vem acima do orçamento. O que provavelmente aconteceu e como ela poderia ter evitado a surpresa?

   *Resposta:* O tokenizador do modelo novo provavelmente gera outra quantidade de tokens para o mesmo texto, e a contagem antiga só valia para o modelo A. No caso da Anthropic, os modelos a partir do Claude 4.7 geram cerca de 30% mais tokens que os anteriores. [[7]](https://platform.claude.com/docs/en/build-with-claude/token-counting) Com o mesmo volume de tickets, a fatura sobe. Marina evitaria a surpresa recontando os prompts com o tokenizador do modelo novo antes de migrar, como a própria Anthropic recomenda, e refazendo o orçamento com esse número, que também pode mudar.

3. *Pergunta (número, limite ou caso novo):* Marina quer garantir que o prompt de cada ticket caiba num limite de 8.000 tokens, e a API de contagem do provedor devolveu 7.800 para um prompt. Ele cabe com segurança? Que cuidados ela deve tomar, e que limite da própria API de contagem importa se ela precisar contar milhares de tickets?

   *Resposta:* Não com segurança. A contagem do provedor é uma estimativa e pode divergir um pouco do real, [[9]](https://platform.claude.com/docs/en/build-with-claude/token-counting) e 7.800 deixa só 200 tokens de folga (2,5%). Marina deve reservar uma margem de segurança e contar com o tokenizador do modelo que vai usar. Para milhares de tickets, a contagem da API é gratuita, mas sujeita a limite de requisições por minuto conforme o nível de uso. [[10]](https://platform.claude.com/docs/en/build-with-claude/token-counting) A alternativa é contar offline com a biblioteca do tokenizador do fornecedor, como o `tiktoken` para modelos da OpenAI.

## Referências

1. OpenAI. *tiktoken*, seção "What is BPE anyway?". https://github.com/openai/tiktoken (acesso em 2026-12-12).
2. Sennrich, R.; Haddow, B.; Birch, A. *Neural Machine Translation of Rare Words with Subword Units*, resumo. https://arxiv.org/html/1508.07909 (acesso em 2026-12-12).
3. Sennrich, R.; Haddow, B.; Birch, A. *Neural Machine Translation of Rare Words with Subword Units*, resumo. https://arxiv.org/html/1508.07909 (acesso em 2026-12-12).
4. Sennrich, R.; Haddow, B.; Birch, A. *Neural Machine Translation of Rare Words with Subword Units*, seção 3.2 (Byte Pair Encoding). https://arxiv.org/html/1508.07909 (acesso em 2026-12-12).
5. OpenAI. *tiktoken*, seção "What is BPE anyway?", propriedades 1 a 3. https://github.com/openai/tiktoken (acesso em 2026-12-12).
6. OpenAI. *tiktoken*, seção "What is BPE anyway?", propriedade 4. https://github.com/openai/tiktoken (acesso em 2026-12-12).
7. Anthropic. *Token counting*, seção "Supported models" (tokenizador novo e recomendação de recontar). https://platform.claude.com/docs/en/build-with-claude/token-counting (acesso em 2026-12-12).
8. Anthropic. *Token counting*, parágrafo de abertura. https://platform.claude.com/docs/en/build-with-claude/token-counting (acesso em 2026-12-12).
9. Anthropic. *Token counting*, seção "How to count message tokens". https://platform.claude.com/docs/en/build-with-claude/token-counting (acesso em 2026-12-12).
10. Anthropic. *Token counting*, seção "Pricing and rate limits". https://platform.claude.com/docs/en/build-with-claude/token-counting (acesso em 2026-12-12).
