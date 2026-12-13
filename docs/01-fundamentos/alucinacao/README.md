---
status: verificado
etapas_criticas: [pergunta, contexto, tem o fato, resposta com citação, não sei, chute plausível, conferir citação]
resumo_modulo: "Por que o modelo responde com algo plausível e falso quando não tem a informação: o treino e o placar de avaliação premiam o chute. Mostra o que reduz o problema (dar a fonte, permitir 'não sei', exigir citação e conferi-la) e por que nenhuma técnica o elimina."
revisar_em: 2027-06-10
---

# Alucinação

## Definição

Uma **alucinação** é uma afirmação plausível, mas falsa, gerada por um modelo de linguagem. [[1]](https://openai.com/index/why-language-models-hallucinate/) A documentação da Anthropic descreve o mesmo problema como texto factualmente incorreto ou inconsistente com o contexto fornecido, [[2]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) isto é, com o texto que a chamada entregou ao modelo, a [janela de contexto](../janela-de-contexto/README.md). O que a distingue de um erro qualquer é a plausibilidade: ela tem a forma de uma resposta correta. O contrário dela é a **abstenção**: o modelo deixar de responder ou dizer que não sabe, em vez de arriscar um palpite.

## Exemplo Real

O assistente de suporte de Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), recebe os artigos de reembolso e de rastreio no contexto. Um cliente pergunta: "Posso mudar o endereço depois que o pedido foi enviado? Em quanto tempo?". Nenhum dos dois artigos trata disso. A resposta abaixo foi escrita à mão para ilustrar o tipo de falha, não saiu de um modelo real:

> Sim, é possível alterar o endereço em até 24 horas após o envio, pelo botão Alterar endereço em Meus pedidos.

A resposta é fluente, tem prazo e nome de botão, e tudo nela é inventado: o prazo e o botão não existem nos artigos. Marina sabe que não pode ler cada conversa, então monta uma mini-avaliação com 10 perguntas: 6 cujas respostas estão nos artigos e 4 que não estão (endereço depois do envio, troca de tamanho, prazo de entrega para uma cidade e cupom de desconto). Ela compara dois comportamentos do assistente, e os resultados por pergunta abaixo foram definidos à mão, para ilustrar a conta (a pontuação foi calculada em Python 3.12.3, em 2026-12-12). O assistente que chuta responde tudo, e por sorte acerta uma das quatro perguntas sem artigo. O que se abstém acerta as seis com artigo e diz "não sei" nas quatro restantes.

| Assistente | Acertos | Erros | Abstenções | Acurácia | Pontos (+1 acerto, −1 erro) |
| --- | --- | --- | --- | --- | --- |
| Chuta sempre | 7 | 3 | 0 | 70% | 4 |
| Abstém-se quando não sabe | 6 | 0 | 4 | 60% | 6 |

Pelo placar de acurácia, o assistente que chuta ganha (70% contra 60%). Pelo placar que desconta cada erro, perde (4 pontos contra 6). Marina fica com duas perguntas: por que o modelo inventa em vez de dizer que não sabe, e o que ela pode fazer no assistente e na avaliação para inventar menos.

## Como Funciona na Prática

O ponto de partida é como o modelo aprende. No pré-treino, ele vê apenas exemplos positivos de linguagem fluente e precisa aproximar a distribuição de todo esse texto, sem nenhum exemplo marcado como falso. [[3]](https://openai.com/index/why-language-models-hallucinate/) Erros de ortografia e de parênteses desaparecem com escala porque seguem padrões, mas fatos arbitrários e raros, como a data de aniversário de um bicho de estimação (o exemplo da OpenAI), não podem ser previstos só pelos padrões e acabam em alucinação. [[4]](https://openai.com/index/why-language-models-hallucinate/) Os autores formalizam isso no paper: se não dá para distinguir afirmações falsas das verdadeiras, os erros do modelo aparecem como erros de classificação binária. [[5]](https://arxiv.org/html/2509.04664) O prazo de alteração de endereço da loja de Marina é um desses fatos: específico, raro e ausente do que o modelo viu, então a continuação mais provável é um prazo plausível, e "24 horas" soa bem.

Isso explica por que o modelo é capaz de inventar, mas não por que continua inventando depois de treinado para ser útil. A OpenAI aponta a avaliação: a maioria dos placares mede o desempenho de um jeito que incentiva o chute em vez da honestidade sobre a incerteza. [[6]](https://openai.com/index/why-language-models-hallucinate/) A analogia é a prova de múltipla escolha: chutar o aniversário de alguém dá 1 chance em 365 de acertar, e responder "não sei" garante zero ponto. [[7]](https://openai.com/index/why-language-models-hallucinate/) Os números do SimpleQA mostram o efeito num par de modelos: um deixou de responder em 52% dos casos, acertou 22% e errou 26%, enquanto o outro se absteve em 1%, acertou 24% e errou 75% (números do System Card do GPT-5 citados pela OpenAI, de um fornecedor e sujeitos a mudança). [[8]](https://openai.com/index/why-language-models-hallucinate/) Pelo placar de acurácia, o segundo é um pouco melhor, mas a taxa de erro dele, que a OpenAI chama de taxa de alucinação, é bem maior. [[9]](https://openai.com/index/why-language-models-hallucinate/) É a tabela de Marina em outra escala: o assistente que chuta ganha na acurácia e perde quando o erro custa algo. A correção proposta é punir mais o erro confiante do que a incerteza e dar crédito parcial a expressões apropriadas de incerteza, [[10]](https://openai.com/index/why-language-models-hallucinate/) e foi isso que Marina fez ao descontar um ponto por erro.

A OpenAI também desfaz dois equívocos. Alucinação não é inevitável, porque o modelo pode se abster quando não tem certeza. [[11]](https://openai.com/index/why-language-models-hallucinate/) Mas, em avaliações difíceis e no uso real, a acurácia nunca chega a 100%, porque algumas perguntas do mundo real não têm resposta determinável. [[12]](https://openai.com/index/why-language-models-hallucinate/) Para Marina, isso significa que o alvo não é um assistente que sempre acerta, e sim um que acerta quando a informação existe e se abstém quando não existe.

O que ela controla fica do lado do contexto e do prompt. A Anthropic recomenda várias técnicas, e Marina combinou três delas. A primeira é dar permissão explícita para admitir incerteza, o que pode reduzir drasticamente a informação falsa. [[13]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) A segunda é a **ancoragem** (*grounding*): prender a resposta ao que o documento diz, o que a página recomenda fazer, em documentos longos (acima de 20 mil tokens), pedindo primeiro as citações literais e só depois a tarefa. [[14]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) Os artigos de Marina são curtos, então ela não pediu essa etapa à parte e foi direto à terceira: tornar a resposta auditável: o modelo cita o trecho de cada afirmação e, se não achar trecho que a sustente, retira a afirmação. [[15]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) A última é restringir o modelo às informações dos documentos fornecidos, sem recorrer ao conhecimento geral. [[16]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) O prompt de sistema de Marina passou a ter estas regras:

```text
Responda usando apenas os artigos abaixo. Para cada afirmação, cite entre aspas o trecho do artigo que a sustenta.
Se os artigos não trazem a informação, responda exatamente: "Não encontrei isso na central de ajuda. Vou encaminhar para um atendente."
```

Pedir citação traz uma vantagem que o prompt sozinho não tem: dá para conferir por programa. Marina escreveu uma checagem que procura cada trecho citado, literalmente, nos artigos (ignorando maiúsculas e espaços), e rodou em três respostas escritas à mão:

| Afirmação do assistente | Trecho citado | Trecho está nos artigos? |
| --- | --- | --- |
| Produto personalizado só tem reembolso com defeito | "Produtos personalizados só têm reembolso se vierem com defeito" | Sim |
| Personalizados são reembolsados em 48 horas | "O reembolso de produtos personalizados é feito em até 48 horas" | Não |
| No cartão o valor volta em 5 dias úteis | "no Pix, em até 5 dias úteis" | Sim |

A conferência pegou a citação inventada da segunda linha. Mas a terceira passou, embora esteja errada: o trecho existe, só que fala do Pix, e a afirmação é sobre cartão (que no artigo é "em até duas faturas"). A checagem mostra que o trecho existe, não que ele sustenta a afirmação; essa segunda parte pede outra verificação, por uma pessoa ou por um segundo modelo. A Anthropic lista ainda comparar várias execuções do mesmo prompt, porque inconsistências entre elas podem indicar alucinação. [[17]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) Marina não mediu o efeito do prompt novo num modelo real; para isso ela precisa do conjunto de teste com as 10 perguntas rodando contra o assistente (assunto do card de golden set).

## Diagrama

![Como a alucinação surge e como reduzi-la: a pergunta e o contexto vão ao modelo; se o fato está no contexto, a resposta cita o trecho e a citação é conferida; se não está, o modelo diz que não sabe quando tem permissão e chuta quando não tem, e um placar só de acurácia premia o chute](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue uma pergunta do cliente de Marina até a resposta:

- *Pergunta:* a mensagem do cliente, enviada ao modelo junto com o contexto.
- *Contexto:* os artigos da central de ajuda, que são a única fonte permitida pelo prompt.
- *Tem o fato:* a decisão central, em amarelo: o modelo procura no contexto a informação que a pergunta pede.
- *Resposta com citação:* se o fato está nos artigos, a resposta cita o trecho que a sustenta.
- *Conferir citação:* o programa procura o trecho literalmente nos artigos; ele confirma que o trecho existe, mas não que sustenta a conclusão.
- *Não sei:* se o fato não está nos artigos e o prompt permite, o modelo diz que não sabe (abstenção).
- *Chute plausível:* se o fato não está e não há permissão, a continuação mais provável é uma resposta fluente e inventada, a alucinação.
- *Placar só acurácia:* a caixa vermelha de baixo, que mostra por que o chute persiste: uma avaliação que não desconta o erro premia quem responde tudo.

## Trade-offs e Armadilhas Comuns

Quatro cuidados valem anotação para o assistente de Marina.

- Mitigar não é eliminar. A própria documentação da Anthropic avisa que as técnicas reduzem muito as alucinações sem eliminá-las, e que informação crítica deve ser validada, principalmente em decisões de alto risco. [[18]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) O paper acrescenta que a busca e o RAG não resolvem tudo: o placar binário continua premiando o chute quando a busca não traz uma resposta confiante. [[19]](https://arxiv.org/html/2509.04664) Para respostas sobre dinheiro ou prazos, mantenha um caminho para um atendente.
- Abster-se tem custo. Na tabela de Marina, o assistente cuidadoso perdeu dez pontos percentuais de acurácia e passou a encaminhar quatro de dez perguntas. É um trade-off de produto: vale mais ter 4 respostas vazias ou 3 inventadas? Quem decide é o custo de cada erro no seu caso, e por isso a pontuação precisa refletir esse custo, não só o acerto.
- A conferência de citação só vê o trecho, não o sentido. Como a terceira linha mostrou, um trecho real pode ser usado para sustentar uma conclusão errada. Trate a checagem automática como uma primeira peneira.
- Ancorar exige que a informação esteja na janela. Se o artigo certo não foi recuperado, a regra "só use os artigos" produz um "não sei" correto, mas inútil para o cliente. Isso empurra o problema para a qualidade da busca (assunto dos cards de RAG), e documentos muito longos trazem o risco do meio do contexto visto no card de janela de contexto.

Quando não usar: pedir citação literal de cada frase torna a resposta mais longa e menos natural para conversas curtas e de baixo risco; nesse caso, só a permissão de dizer "não sei" e a restrição aos documentos já cobrem boa parte do problema.

## Termos Novos

- **Alucinação** — afirmação plausível, mas falsa, gerada por um modelo de linguagem, com a forma de uma resposta correta.
- **Abstenção** — o modelo deixar de responder ou dizer que não sabe, em vez de arriscar um palpite.
- **Ancoragem** — basear a resposta em trechos do texto fornecido (*grounding*), de modo que cada afirmação possa ser conferida na fonte.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina compara um assistente que chuta sempre e um que se abstém quando não sabe. Qual ela deve escolher para o suporte da loja, como a escolha depende do placar usado e qual o custo da opção escolhida?

   *Resposta:* Para um suporte em que o erro custa mais do que uma pergunta encaminhada, o assistente que se abstém. Na mini-avaliação de 10 perguntas, o que chuta tem 70% de acurácia e 4 pontos; o que se abstém tem 60% e 6 pontos. Pelo placar só de acurácia, o que chuta ganha; no placar que dá +1 por acerto e −1 por erro, ele perde, e a punição maior do erro confiante do que da incerteza é justamente o que a OpenAI propõe. [[10]](https://openai.com/index/why-language-models-hallucinate/) O custo da abstenção é perder dez pontos percentuais de acurácia e encaminhar 4 de 10 perguntas, ou seja, 4 respostas vazias contra 3 inventadas. Quem decide é o custo de cada erro no caso dela, e por isso a pontuação precisa refletir esse custo.

2. *Pergunta (falha ou armadilha):* Marina implementou uma checagem que confere se o trecho citado existe literalmente nos artigos e passou a confiar nela como garantia. O que a checagem pega, o que deixa passar e o que fazer a respeito?

   *Resposta:* A checagem pega a citação inventada: no exemplo, o trecho sobre "48 horas" para produtos personalizados não existe nos artigos e foi barrado. Ela deixa passar o trecho real usado para sustentar uma conclusão errada: a afirmação "no cartão o valor volta em 5 dias úteis" citou "no Pix, em até 5 dias úteis", que existe, mas fala do Pix (no cartão é "em até duas faturas"). A checagem mostra que o trecho existe, não que ele sustenta a afirmação, então deve ser tratada como uma primeira peneira, completada por uma pessoa ou por um segundo modelo. Comparar várias execuções do mesmo prompt também ajuda, porque inconsistências entre elas podem indicar alucinação, [[17]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) e nenhuma técnica elimina o problema, então informação crítica deve ser validada. [[18]](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) Para dinheiro e prazos, mantenha um caminho para um atendente.

3. *Pergunta (número, limite ou caso novo):* No exemplo do doc, quais são os números de acurácia e de pontos dos dois assistentes? E no SimpleQA citado, o que a comparação entre os dois modelos mostra sobre acurácia e taxa de erro, e por que a acurácia não chega a 100%?

   *Resposta:* No exemplo, o assistente que chuta tem 7 acertos, 3 erros e nenhuma abstenção (70% de acurácia, 4 pontos); o que se abstém tem 6 acertos, nenhum erro e 4 abstenções (60%, 6 pontos). No SimpleQA, um modelo se absteve em 52%, acertou 22% e errou 26%; o outro se absteve em 1%, acertou 24% e errou 75%. [[8]](https://openai.com/index/why-language-models-hallucinate/) O segundo é um pouco melhor em acurácia (24% contra 22%), mas a taxa de erro dele, que a OpenAI chama de taxa de alucinação, é bem maior. [[9]](https://openai.com/index/why-language-models-hallucinate/) Esses números vêm do System Card do GPT-5, são de um fornecedor e podem mudar. Em avaliações difíceis e no uso real, a acurácia nunca chega a 100% porque algumas perguntas do mundo real não têm resposta determinável. [[12]](https://openai.com/index/why-language-models-hallucinate/)

## Referências

1. OpenAI. *Why language models hallucinate*, seção What are hallucinations?. https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
2. Anthropic. *Reduce hallucinations*, parágrafo de abertura. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (acesso em 2026-12-12).
3. OpenAI. *Why language models hallucinate*, seção How hallucinations originate from next-word prediction (só exemplos positivos). https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
4. OpenAI. *Why language models hallucinate*, seção How hallucinations originate from next-word prediction (fatos arbitrários e raros). https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
5. Kalai, A. T. et al. *Why Language Models Hallucinate*, Abstract. https://arxiv.org/html/2509.04664 (acesso em 2026-12-12).
6. OpenAI. *Why language models hallucinate*, seção Teaching to the test. https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
7. OpenAI. *Why language models hallucinate*, seção Teaching to the test (exemplo do aniversário, 1 em 365). https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
8. OpenAI. *Why language models hallucinate*, seção Teaching to the test (tabela do SimpleQA). https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
9. OpenAI. *Why language models hallucinate*, seção Teaching to the test (taxa de erro como taxa de alucinação). https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
10. OpenAI. *Why language models hallucinate*, seção A better way to grade evaluations. https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
11. OpenAI. *Why language models hallucinate*, seção Conclusions (alucinação não é inevitável). https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
12. OpenAI. *Why language models hallucinate*, seção Conclusions (a acurácia não chega a 100%). https://openai.com/index/why-language-models-hallucinate/ (acesso em 2026-12-12).
13. Anthropic. *Reduce hallucinations*, seção Basic hallucination minimization strategies (permitir "não sei"). https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (acesso em 2026-12-12).
14. Anthropic. *Reduce hallucinations*, seção Basic hallucination minimization strategies (citações literais). https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (acesso em 2026-12-12).
15. Anthropic. *Reduce hallucinations*, seção Basic hallucination minimization strategies (verificar com citações). https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (acesso em 2026-12-12).
16. Anthropic. *Reduce hallucinations*, seção Advanced techniques (External knowledge restriction). https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (acesso em 2026-12-12).
17. Anthropic. *Reduce hallucinations*, seção Advanced techniques (Best-of-N verification). https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (acesso em 2026-12-12).
18. Anthropic. *Reduce hallucinations*, último parágrafo. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (acesso em 2026-12-12).
19. Kalai, A. T. et al. *Why Language Models Hallucinate*, seção 5 (Search and reasoning are not panaceas). https://arxiv.org/html/2509.04664 (acesso em 2026-12-12).
