---
status: verificado
etapas_criticas: [prompt de sistema, documentos, histórico, janela de contexto, resposta, limite]
resumo_modulo: "Tudo o que o modelo sabe numa chamada é o que está na janela: instruções, documentos, histórico e a própria resposta. Ela é finita, cresce a cada turno e perde qualidade antes de encher quando o que importa fica no meio de muito texto."
revisar_em: 2027-06-10
---

# Janela de contexto

## Definição

A **janela de contexto** é todo o texto que um modelo de linguagem consegue consultar ao gerar uma resposta, incluindo a própria resposta. [[1]](https://platform.claude.com/docs/en/build-with-claude/context-windows) Funciona como uma "memória de trabalho" da chamada, diferente do grande conjunto de dados em que o modelo foi treinado. [[2]](https://platform.claude.com/docs/en/build-with-claude/context-windows) Ela é medida em [tokens](../tokens/README.md) e tem um tamanho máximo que depende do modelo: o que a chamada precisa saber (instruções, histórico, documentos) precisa caber ali, junto com o espaço da resposta.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), montou um assistente de suporte sobre a central de ajuda. A cada mensagem do cliente, o programa dela envia ao modelo, de uma vez, o [prompt de sistema](../prompting/README.md) com as regras do assistente, dois artigos da central de ajuda (reembolso e rastreio) e toda a conversa até ali. Como o programa reenvia a conversa inteira a cada chamada, tudo o que o modelo precisa saber vai de novo em cada vez. Marina contou os tokens de cada parte e de cada turno de uma conversa de oito mensagens, usando o encoding `o200k_base` do `tiktoken` (versão 0.14.0, Python 3.12.3, executado em 2026-12-12). É uma contagem de um tokenizador da OpenAI, usada aqui só para a ordem de grandeza; o tokenizador do modelo que ela vai usar contaria de outro jeito.

```python
import tiktoken

enc = tiktoken.get_encoding('o200k_base')
n = lambda texto: len(enc.encode(texto))

fixo = n(prompt_de_sistema) + n(artigo_reembolso) + n(artigo_rastreio)  # 101 + 263 + 240 = 604
historico = 0
for pergunta, resposta in turnos:
    entrada = fixo + historico + n(pergunta)  # o que vai na chamada deste turno
    historico += n(pergunta) + n(resposta)  # a conversa cresce
```

A conversa de Marina começa com um pedido que não chegou, passa pelo reembolso e termina numa troca de endereço. O resultado:

| Turno | Tokens de entrada | Tokens da resposta | Soma |
| --- | --- | --- | --- |
| 1 | 616 | 47 | 663 |
| 2 | 684 | 36 | 720 |
| 3 | 734 | 37 | 771 |
| 4 | 783 | 40 | 823 |
| 5 | 839 | 28 | 867 |
| 6 | 875 | 22 | 897 |
| 7 | 914 | 38 | 952 |
| 8 | 964 | 31 | 995 |
| Total | 6.409 | 279 | 6.688 |

O texto da conversa em si, perguntas e respostas somadas, tem só 391 tokens. Mesmo assim, as oito chamadas processaram 6.688 tokens, cerca de 17 vezes mais, porque o prefixo fixo de 604 tokens (4.832 no total) e o histórico (1.465 tokens reenviados) voltam a cada turno. Marina fica com três perguntas: o que exatamente conta como janela, o que acontece quando a conversa deixa de caber (num modelo hipotético de janela de 1.000 tokens, o turno 6 já não caberia: 875 de entrada mais 150 reservados para a resposta dá 1.025) e se, quando tudo cabe, o modelo realmente usa tudo o que está lá.

## Como Funciona na Prática

A resposta à primeira pergunta é "tudo". Conta o prompt de sistema, cada mensagem do histórico, incluindo resultados de ferramentas, imagens e documentos, e as definições das ferramentas, [[3]](https://platform.claude.com/docs/en/build-with-claude/context-windows) e conta também o que o modelo gera no turno, o raciocínio extra (*thinking*) incluído. [[4]](https://platform.claude.com/docs/en/build-with-claude/context-windows) Por isso a conta de Marina soma entrada e resposta, e por isso vale estimar o tamanho de uma requisição antes de enviá-la, com a API de contagem de tokens do fornecedor (a Anthropic oferece uma). [[5]](https://platform.claude.com/docs/en/build-with-claude/context-windows)

O que fez a conversa de Marina inchar de 391 para 6.688 tokens processados foi o acúmulo. Numa chamada de API comum, cada mensagem do usuário e cada resposta do assistente se acumulam na janela e os turnos anteriores são preservados por inteiro, [[6]](https://platform.claude.com/docs/en/build-with-claude/context-windows) então o histórico que Marina reenvia só cresce. Existe um mecanismo que muda o preço dos tokens repetidos, o cache de prompt (assunto de outro card), mas a documentação é clara em que ele muda o que se paga, não o que conta como janela. [[7]](https://platform.claude.com/docs/en/build-with-claude/context-windows)

O tamanho da janela é uma escolha do modelo. Na data de acesso, a Anthropic lista modelos com janela de 1 milhão de tokens, [[8]](https://platform.claude.com/docs/en/build-with-claude/context-windows) enquanto os demais modelos Claude têm 200 mil, [[9]](https://platform.claude.com/docs/en/build-with-claude/context-windows) e uma única requisição a um modelo de 1 milhão pode gerar até 128 mil tokens de saída (o parâmetro **max_tokens** da API é o teto de tokens da resposta). [[10]](https://platform.claude.com/docs/en/build-with-claude/context-windows) São números de um fornecedor, que mudam a cada geração de modelos. Se só a entrada já passa da janela, a API da Anthropic recusa a requisição com um erro 400 em qualquer modelo. [[11]](https://platform.claude.com/docs/en/build-with-claude/context-windows) O caso mais traiçoeiro é o do turno 6 do modelo hipotético de Marina: a entrada (875) cabe, mas entrada mais o teto de resposta (150) não. Nos modelos Claude 4.5 em diante, a API aceita a requisição e, se a geração bate no limite da janela, ela para com o motivo `model_context_window_exceeded`. [[12]](https://platform.claude.com/docs/en/build-with-claude/context-windows) Na prática, isso pode deixar a resposta cortada no meio, sem erro de requisição.

A primeira tentativa de Marina para a conversa que não cabe é a mais simples, descartar os turnos mais antigos. No modelo hipotético, ela teria de tirar o turno 1 para o turno 6 caber e também o turno 2 para o turno 7 caber (914 de entrada mais 150 reservados passa de 1.000; sem os dois primeiros turnos, que somam 116 tokens, sobram 798 mais 150). Só que o turno 2 é justamente o que diz que o pedido é o BR-48213 e que o status está parado há seis dias. No turno 8, quando o cliente pergunta sobre trocar o endereço, o assistente já não sabe de qual pedido se trata. O descarte coube na janela, mas perdeu o que importava. A alternativa se chama **compactação**: resumir as partes antigas da conversa para que ela continue além do limite, o que a API da Anthropic faz no servidor [[13]](https://platform.claude.com/docs/en/build-with-claude/context-windows) (em beta, para os modelos Claude 4.6 em diante, na data de acesso). [[14]](https://platform.claude.com/docs/en/build-with-claude/context-windows) Outra estratégia é limpar só os resultados antigos de ferramentas, em fluxos de agentes. [[15]](https://platform.claude.com/docs/en/build-with-claude/context-windows) Em qualquer delas, o resumo é uma reescrita, então o código do pedido precisa sobreviver a ela; vale conferir isso nos testes.

Ainda falta a terceira pergunta de Marina: se tudo cabe, o modelo usa tudo? A documentação da Anthropic diz que não necessariamente: conforme o número de tokens cresce, a precisão e a lembrança do modelo pioram, um fenômeno chamado **context rot** (algo como "apodrecimento do contexto"), [[16]](https://platform.claude.com/docs/en/build-with-claude/context-windows) e por isso escolher o que entra na janela é tão importante quanto o espaço disponível. [[17]](https://platform.claude.com/docs/en/build-with-claude/context-windows) O trabalho de Liu e colegas, de 2023, mediu um caso concreto: o desempenho costuma ser mais alto quando a informação relevante está no começo ou no fim do contexto. [[18]](https://arxiv.org/html/2307.03172) Esse desenho de desempenho é chamado de **curva em U** (alto nas pontas, baixo no meio). Num teste de perguntas sobre vários documentos, o desempenho do GPT-3.5-Turbo chegou a cair mais de 20% quando a resposta estava no meio, [[19]](https://arxiv.org/html/2307.03172) e no pior caso, com 20 ou 30 documentos, ficou abaixo do desempenho sem nenhum documento (56,1%). [[20]](https://arxiv.org/html/2307.03172) Os autores também observaram que modelos de contexto estendido não são necessariamente melhores em usar o contexto, [[21]](https://arxiv.org/html/2307.03172) e que passar de 20 para 50 documentos recuperados melhorou o resultado só de leve (cerca de 1,5% no GPT-3.5-Turbo). [[22]](https://arxiv.org/html/2307.03172) Esses são modelos de 2023, e o próprio paper mostra que alguns modelos acertaram perfeitamente uma tarefa mais simples de recuperar um valor pela chave; [[23]](https://arxiv.org/html/2307.03172) o ponto para Marina é que a posição importa e precisa ser medida no modelo dela, não que os modelos de hoje se comportem igual.

Para o assistente de Marina, o que isso muda é a arrumação. Com dois artigos, o risco é pequeno, mas se ela passar de dois para vinte artigos recuperados (o cenário do paper), a ordem passa a pesar. A regra prática é pôr o que não pode ser esquecido, como as regras do prompt de sistema, no começo; pôr a pergunta do cliente no fim; e recuperar poucos artigos bons em vez de muitos (assunto do módulo de [RAG](../../02-rag/chunking/README.md)).

## Diagrama

![Como a janela de contexto funciona: prompt de sistema, documentos e histórico entram juntos na janela, o modelo gera a resposta, que volta ao histórico no turno seguinte; quando não cabe, a compactação resume o antigo, e o modelo lê pior o que está no meio](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue o que entra na chamada de Marina até a resposta e o que acontece quando a conversa cresce:

- *Prompt de sistema:* as regras do assistente, reenviadas em toda chamada (101 tokens no exemplo).
- *Documentos:* os artigos de reembolso e de rastreio, também reenviados em todo turno (263 e 240 tokens).
- *Histórico:* os turnos anteriores, que crescem a cada turno e recebem de volta cada resposta.
- *Janela de contexto:* a caixa amarela onde as três partes se juntam, com tamanho máximo; tudo o que está nela conta, e a resposta também.
- *Resposta:* o que o modelo gera, que ocupa espaço da janela e volta ao histórico no turno seguinte.
- *Limite:* a caixa vermelha do alto, quando a entrada mais o espaço da resposta não cabe; a compactação resume o antigo para a conversa voltar a caber.
- *Meio se perde:* a outra caixa vermelha, o risco de mesmo o que cabe ser mal aproveitado quando fica no meio de um contexto longo (a curva em U).

## Trade-offs e Armadilhas Comuns

Quatro cuidados valem anotação para o assistente de Marina.

- Janela grande não dispensa curar o contexto. Mesmo com 1 milhão de tokens, a qualidade cai com o volume (context rot) e a posição da informação importa; encher a janela "porque cabe" é pagar mais por uma resposta que pode piorar. Meça no seu modelo, com perguntas reais e a resposta certa marcada, em vez de supor que mais contexto ajuda (assunto do card de golden set).
- O custo cresce com o histórico, não só com a pergunta nova. No exemplo, 391 tokens de conversa viraram 6.688 processados em oito turnos, e conversas longas seguem esse padrão. Há também faixas de preço por tamanho: na data de acesso, no Claude Haiku 5.5 os prompts acima de 100 mil tokens custam mais. [[24]](https://platform.claude.com/docs/en/build-with-claude/context-windows) Preços e limites mudam, então confira a página do fornecedor.
- Reserve espaço para a resposta. Entrada que cabe sozinha pode estourar quando somada ao teto de saída; defina o teto de tokens da resposta de acordo com o que a tarefa precisa e some os dois ao conferir o limite.
- Descartar ou resumir o histórico pode apagar o fato que importa. Antes de escolher a estratégia, liste o que não pode se perder (como o código do pedido no exemplo) e teste que isso sobrevive.

Quando não usar uma janela cheia: se a tarefa depende de poucos fatos, uma busca que traga só os trechos relevantes tende a custar menos e a evitar o "meio" do contexto. Quando o texto é pequeno, como na conversa de Marina, nada disso pesa; os cuidados passam a valer quando a conversa, os documentos ou os resultados de ferramentas crescem.

## Termos Novos

- **Janela de contexto** — todo o texto que o modelo consegue consultar numa chamada, incluindo a resposta que ele gera, com tamanho máximo medido em tokens.
- **max_tokens** — parâmetro da API que define o teto de tokens da resposta.
- **Compactação** — resumo automático das partes antigas de uma conversa para que ela continue além do limite da janela.
- **Context rot** — perda de precisão e de lembrança do modelo à medida que o contexto cresce, mesmo antes de a janela encher.
- **Curva em U** — padrão de desempenho em que o modelo aproveita melhor a informação do começo e do fim do contexto e pior a do meio.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina precisa manter conversas longas no assistente de suporte e a janela do modelo está enchendo. Ela pode descartar os turnos mais antigos ou resumir (compactar) o histórico. Qual caminho seguir, por que, e que cuidado ter com cada um?

   *Resposta:* Descartar é a saída mais simples, mas apaga fatos: no modelo hipotético de 1.000 tokens, ela teria de tirar o turno 1 para o turno 6 caber e também o turno 2 para o turno 7 caber (os dois somam 116 tokens), e o turno 2 é o que traz o pedido BR-48213 parado há seis dias, então no turno 8 o assistente já não sabe de qual pedido se trata. A alternativa é a compactação, que resume as partes antigas para a conversa continuar além do limite e que a API da Anthropic faz no servidor, [[13]](https://platform.claude.com/docs/en/build-with-claude/context-windows) em beta para os modelos Claude 4.6 em diante na data de acesso. [[14]](https://platform.claude.com/docs/en/build-with-claude/context-windows) O resumo é uma reescrita, então o código do pedido precisa sobreviver a ela. Nos dois caminhos, o cuidado é listar antes o que não pode se perder e testar que isso sobrevive.

2. *Pergunta (falha ou armadilha):* Um colega diz: "meu modelo tem janela de 1 milhão de tokens, então posso colocar 50 documentos recuperados na chamada e a qualidade só melhora". O que está errado nessa conclusão e como organizar o contexto?

   *Resposta:* "Caber" não é o mesmo que "ser bem aproveitado". Conforme o número de tokens cresce, a precisão e a lembrança do modelo pioram (context rot), [[16]](https://platform.claude.com/docs/en/build-with-claude/context-windows) e escolher o que entra na janela é tão importante quanto o espaço disponível. [[17]](https://platform.claude.com/docs/en/build-with-claude/context-windows) No trabalho de Liu e colegas, de 2023, o desempenho do GPT-3.5-Turbo chegou a cair mais de 20% quando a resposta estava no meio, [[19]](https://arxiv.org/html/2307.03172) e no pior caso, com 20 ou 30 documentos, ficou abaixo do desempenho sem nenhum documento (56,1%). [[20]](https://arxiv.org/html/2307.03172) Passar de 20 para 50 documentos melhorou só de leve (cerca de 1,5%). [[22]](https://arxiv.org/html/2307.03172) São modelos de 2023, então a posição precisa ser medida no modelo de Marina. Na prática: as regras do prompt de sistema no começo, a pergunta do cliente no fim e poucos artigos bons em vez de muitos. Encher a janela também custa mais: no Claude Haiku 5.5, prompts acima de 100 mil tokens têm preço maior na data de acesso. [[24]](https://platform.claude.com/docs/en/build-with-claude/context-windows)

3. *Pergunta (número, limite ou caso novo):* No modelo hipotético de 1.000 tokens com 150 reservados para a resposta, em que turno a conversa de Marina deixa de caber e com quantos tokens? E por que, em oito turnos, 391 tokens de conversa viraram 6.688 tokens processados, e o cache de prompt resolve a falta de espaço na janela?

   *Resposta:* Deixa de caber no turno 6: a entrada (875 tokens) cabe sozinha, mas 875 mais 150 reservados dá 1.025. Nos modelos Claude 4.5 em diante, a API aceita a requisição e a geração para com o motivo `model_context_window_exceeded` ao bater no limite, [[12]](https://platform.claude.com/docs/en/build-with-claude/context-windows) o que pode deixar a resposta cortada no meio. Os 6.688 tokens processados vêm de o prefixo fixo de 604 tokens (4.832 no total em oito turnos) e o histórico (1.465 tokens reenviados) voltarem a cada chamada, já que os turnos anteriores são preservados por inteiro. [[6]](https://platform.claude.com/docs/en/build-with-claude/context-windows) O cache de prompt não resolve a janela, porque muda o que se paga, não o que conta como janela. [[7]](https://platform.claude.com/docs/en/build-with-claude/context-windows)

## Referências

1. Anthropic. *Context windows*, seção How the context window works, primeiro parágrafo. https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
2. Anthropic. *Context windows*, seção How the context window works, primeiro parágrafo (diferença para os dados de treino). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
3. Anthropic. *Context windows*, seção How the context window works (tudo na requisição conta). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
4. Anthropic. *Context windows*, seção How the context window works (a saída também conta). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
5. Anthropic. *Context windows*, seção How the context window works, último parágrafo (API de contagem de tokens). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
6. Anthropic. *Context windows*, seção How the context window works, lista Progressive token accumulation. https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
7. Anthropic. *Context windows*, seção Manage context with compaction (cache de prompt e janela). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
8. Anthropic. *Context windows*, seção Context window sizes by model (modelos de 1 milhão de tokens). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
9. Anthropic. *Context windows*, seção Context window sizes by model (demais modelos, 200 mil). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
10. Anthropic. *Context windows*, seção Context window sizes by model (saída de até 128 mil tokens). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
11. Anthropic. *Context windows*, seção Context window overflow behavior (erro 400). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
12. Anthropic. *Context windows*, seção Context window overflow behavior (parada na janela). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
13. Anthropic. *Context windows*, seção Manage context with compaction. https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
14. Anthropic. *Context windows*, seção Manage context with compaction (disponibilidade em beta). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
15. Anthropic. *Context windows*, seção Manage context with compaction (Tool result clearing). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
16. Anthropic. *Context windows*, seção How the context window works (context rot). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
17. Anthropic. *Context windows*, seção How the context window works (curar o contexto). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
18. Liu, N. F. et al. *Lost in the Middle: How Language Models Use Long Contexts*, Abstract. https://arxiv.org/html/2307.03172 (acesso em 2026-12-12).
19. Liu, N. F. et al. *Lost in the Middle*, seção 2.3 (queda de mais de 20%). https://arxiv.org/html/2307.03172 (acesso em 2026-12-12).
20. Liu, N. F. et al. *Lost in the Middle*, seção 2.3 (pior caso abaixo do desempenho sem documentos). https://arxiv.org/html/2307.03172 (acesso em 2026-12-12).
21. Liu, N. F. et al. *Lost in the Middle*, seção 1 (modelos de contexto estendido). https://arxiv.org/html/2307.03172 (acesso em 2026-12-12).
22. Liu, N. F. et al. *Lost in the Middle*, seção 1 (50 documentos contra 20). https://arxiv.org/html/2307.03172 (acesso em 2026-12-12).
23. Liu, N. F. et al. *Lost in the Middle*, seção 3, legenda da Figura 7 (recuperação de chave e valor). https://arxiv.org/html/2307.03172 (acesso em 2026-12-12).
24. Anthropic. *Context windows*, seção Context window sizes by model (preço acima de 100 mil tokens). https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-12).
