---
status: verificado
etapas_criticas: [tarefa, modelo decide, executar a tool, resultado, resposta final, limite de turnos]
resumo_modulo: "O que é um agente: o modelo decidindo o próximo passo em um laço de tool calls até terminar. Mostra o laço turno a turno, onde ele quebra com modelos pequenos (decisões tomadas antes do resultado, ações com efeito colateral), por que limitar turnos e gasto, e quando um workflow em código é a escolha melhor."
revisar_em: 2027-06-11
---

# Agentes

## Definição

Um **agente** é um sistema em que o modelo dirige o próprio processo e o uso de [tools](../tool-use/README.md), decidindo a cada passo o que fazer em seguida, em vez de seguir um roteiro escrito antes pelo código. [[1]](https://www.anthropic.com/research/building-effective-agents) Na prática, costuma ser só um modelo usando tools com base no retorno do ambiente, dentro de um laço. [[2]](https://www.anthropic.com/research/building-effective-agents) Esse é o **laço do agente**: a cada **turno** (uma passada pelo laço) [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop) o modelo produz uma saída, o código executa as tool calls que ela pedir e devolve os resultados, e o ciclo se repete até o modelo responder sem pedir nenhuma tool. [[4]](https://code.claude.com/docs/en/agent-sdk/agent-loop) O contraponto é o **workflow**, um sistema em que o modelo e as tools são orquestrados por caminhos de código definidos de antemão. [[5]](https://www.anthropic.com/research/building-effective-agents)

## Exemplo Real

Marina, a desenvolvedora da loja virtual do card de [tool use](../tool-use/README.md) (cenário ilustrativo), deu uma segunda tool ao assistente de suporte: `abrir_chamado(pedido_id, motivo)`, que abre um chamado para a equipe humana. Ao contrário de `consultar_pedido`, que só lê, essa tool tem **efeito colateral**: muda algo fora da conversa, e descartar a resposta do modelo não desfaz a mudança. Ela montou uma base de teste com três pedidos (4821 em transporte, 5307 entregue e 6120 atrasado) e reaproveitou o laço do card anterior, com limite de 6 turnos. O experimento foi executado em 2026-12-13 na CPU, com o `Qwen2.5-1.5B-Instruct` (sempre o token mais provável, sem sorteio), Python 3.11.15, `transformers` 5.27.1 e `torch` 2.15.0, e sem prompt de sistema próprio. Um modelo desse tamanho é bem menos capaz do que os de fronteira, então os resultados mostram como o laço se comporta e quebra, e não quanto um modelo melhor acertaria. Marina testou quatro mensagens, e a coluna "Chamados esperados" é o que um atendente humano faria:

| Mensagem | Chamados esperados | Chamados abertos | Turnos | Tokens de entrada somados |
| --- | --- | --- | --- | --- |
| "Cadê meu pedido 4821?" | nenhum | nenhum | 2 | 845 |
| "O pedido 6120 está atrasado? Se estiver, abra um chamado." | 1 (pedido 6120) | 1 (pedido 6120) | 2 | 938 |
| "O pedido 5307 está atrasado? Se estiver, abra um chamado." | nenhum | 1 (pedido 5307) | 2 | 938 |
| "Veja os pedidos 4821 e 6120 e abra um chamado para os que estiverem atrasados." | 1 (pedido 6120) | nenhum | 2 | 956 |

Na terceira linha, o assistente abriu o chamado C-1001 para um pedido que já tinha sido entregue, e a resposta final só disse que o pedido foi entregue na data prevista, sem mencionar o chamado. Na quarta, consultou os dois pedidos, respondeu que o 6120 estava atrasado e parou, sem abrir o chamado que o cliente pediu. Já na primeira, o laço fez o que se espera, em dois turnos. Marina tem então três perguntas: por que o laço se comportou assim, o que o torna um agente de verdade e quando esse custo compensa em vez de escrever os passos em código.

## Como Funciona na Prática

O laço de Marina é o laço descrito pelas duas documentações. No SDK da OpenAI (um **SDK** é a biblioteca que o fornecedor oferece para montar agentes), o executor chama o modelo; se a saída é a resposta final, o laço termina, e se há tool calls, ele as executa, anexa os resultados e chama o modelo de novo. [[6]](https://openai.github.io/openai-agents-python/running_agents/) Nesse SDK, a resposta final é um texto do tipo esperado e sem nenhuma tool call. [[7]](https://openai.github.io/openai-agents-python/running_agents/) Na primeira mensagem do experimento foram dois turnos: no primeiro, o modelo pediu `consultar_pedido` com o código 4821 (385 tokens de entrada); no segundo, com o resultado no histórico (460 tokens), respondeu em texto que o pedido estava em transporte e chegaria em 18 de dezembro. A entrada cresce a cada volta porque o histórico se acumula no contexto. [[8]](https://code.claude.com/docs/en/agent-sdk/agent-loop) O custo de um agente sobe, portanto, com o número de turnos, como mostram os 845 contra 460 tokens desta mensagem quando a consulta é feita em código.

O que faz do laço um agente é a decisão de cada turno depender do que o turno anterior trouxe. A Anthropic destaca que o agente precisa obter do ambiente, a cada passo, a "verdade de campo" (resultados de tool calls ou execução de código) para medir o próprio progresso. [[9]](https://www.anthropic.com/research/building-effective-agents) Foi isso que faltou nos casos de Marina. Na mensagem "o pedido 5307 está atrasado? se estiver, abra um chamado", o modelo pediu `consultar_pedido` e `abrir_chamado` no mesmo turno, antes de ver que o pedido estava entregue. O condicional "se estiver" foi resolvido pelo modelo antes de existir resultado, então o laço virou um plano de um passo só. Pedir várias tool calls de uma vez é permitido: o SDK da Anthropic descreve que, num turno com várias chamadas, ele pode executá-las em paralelo ou em sequência, conforme a tool. [[10]](https://code.claude.com/docs/en/agent-sdk/agent-loop) Marina tentou a saída mais simples, um prompt de sistema com "Chame uma ferramenta por vez e espere o resultado antes de decidir o próximo passo", e o modelo repetiu exatamente as mesmas duas chamadas nas mensagens do 5307 e do 6120.

Então ela mudou o código, não o prompt: só a primeira tool call de cada turno é executada, e as demais voltam como erro ("chamada não executada; faça uma chamada por vez e espere o resultado da anterior"). Para o pedido 5307, nenhum chamado foi aberto. Só que, para o 6120, o modelo também não tentou de novo: respondeu que houve um erro ao abrir o chamado e não abriu nenhum, e na mensagem dos dois pedidos consultou só o 4821. A trava impediu o dano, mas o modelo não reagiu ao erro com um segundo turno. O mesmo padrão apareceu com o `Qwen2.5-3B-Instruct`, sem a trava: nas mensagens do 5307 e do 6120 ele abriu o chamado sem consultar o pedido (certo para o 6120 só por sorte, errado para o 5307), e na mensagem dos dois pedidos fez quatro chamadas num único turno, abrindo chamado inclusive para o 4821, que estava em transporte.

Um pedido que depende de um resultado anterior mostrou o mesmo limite. Com uma terceira tool, `contato_transportadora(nome)`, Marina perguntou "Qual o telefone da transportadora do pedido 4821?". A resposta exigia consultar o pedido para descobrir a transportadora, e os dois modelos pularam esse passo: o de 1,5 bilhão de parâmetros chamou a tool com o nome inventado "DHL" e o de 3 bilhões com o próprio código "4821". Depois do erro, os dois pediram mais detalhes ao cliente em vez de consultar o pedido, e o de 1,5 bilhão ainda ignorou um erro que dizia explicitamente para usar `consultar_pedido`. Nenhum teste chegou ao limite de turnos: com o sistema de pedidos simulado como fora do ar, o modelo de 1,5 bilhão pediu desculpas depois de uma chamada com erro, em vez de repetir a chamada. O limite existe para o outro caso, o do modelo que insiste.

O limite de turnos, o **max_turns**, é o freio do laço. No SDK da Anthropic o limite é opcional, e por padrão não há limite. [[11]](https://code.claude.com/docs/en/agent-sdk/agent-loop) O turno final, só com texto, também conta; sem ele, o laço termina com um erro de limite e sem resposta final. [[12]](https://code.claude.com/docs/en/agent-sdk/agent-loop) No SDK da OpenAI, passar do limite levanta a exceção `MaxTurnsExceeded`, o sinal de que o agente não terminou no número de chamadas ao modelo permitido. [[13]](https://openai.github.io/openai-agents-python/running_agents/) A Anthropic lembra que condições de parada, como um número máximo de iterações, são comuns para manter o controle. [[14]](https://www.anthropic.com/research/building-effective-agents) O SDK da Anthropic também aceita um teto de gasto estimado, que interrompe o laço. [[15]](https://code.claude.com/docs/en/agent-sdk/agent-loop) No SDK da Anthropic, com `max_turns` em 1, uma tarefa como a de Marina (uma tool call e uma resposta) terminaria sem resposta final. [[12]](https://code.claude.com/docs/en/agent-sdk/agent-loop) O `range(6)` dela é a versão mínima dessa ideia: sem ele, um laço que não converge segue gastando tokens e executando tools.

A pergunta que sobra é se Marina precisava de um agente. Para essas mensagens, não. Os passos são conhecidos: consultar cada pedido, comparar o status com "atrasado" e abrir o chamado só nesse caso. Em código, é um workflow:

```python
def tratar_atrasos(pedido_ids):
    for pedido_id in pedido_ids:
        pedido = consultar_pedido(pedido_id)
        if pedido['status'] == 'atrasado':
            abrir_chamado(pedido_id, 'Pedido atrasado')
```

Rodado sobre os pedidos citados nas três mensagens com condicional, esse código abriu chamado para nenhum pedido no caso do 5307 e só para o 6120 nos outros dois, sem depender de modelo. Na primeira mensagem, um workflow com a consulta feita em código e o modelo só redigindo a resposta usou uma chamada ao modelo (460 tokens de entrada, contra 845 do laço) e produziu o mesmo texto, em 17,6 segundos contra 28,5 (execução única na CPU, tempos só indicativos). A Anthropic resume a diferença assim: workflows dão previsibilidade e consistência em tarefas bem definidas, [[16]](https://www.anthropic.com/research/building-effective-agents) e agentes servem a problemas abertos, em que é difícil ou impossível prever o número de passos. [[17]](https://www.anthropic.com/research/building-effective-agents) O atendimento ao cliente aparece na lista dela como bom encaixe, justamente pela mistura de conversa, acesso a informação externa e ações. [[18]](https://www.anthropic.com/research/building-effective-agents) Um caso do tipo de Marina que pediria um agente é o cliente que escreve "o pedido chegou quebrado, o que eu faço?": a quantidade de consultas varia (ilustração, não testada). Para os fluxos fixos, código é mais barato e previsível.

## Diagrama

![Como o agente funciona: a tarefa do cliente chega ao modelo com as tools; o modelo decide o próximo passo e pede tool calls, o código executa e devolve o resultado ao histórico, o turno é contado contra o limite de turnos ou de gasto e o laço volta ao modelo até ele responder sem tool call; os riscos são decidir antes do resultado, ações com efeito colateral sem trava e o estouro do limite sem resposta final](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue uma tarefa de Marina até a resposta:

- *Tarefa do cliente:* a mensagem que chega, como "o pedido 6120 está atrasado? se estiver, abra um chamado", enviada ao modelo junto com as definições das tools.
- *Modelo decide o próximo passo:* a cada turno ele escolhe entre pedir tools ou responder; se não pedir nenhuma, o laço termina na resposta final.
- *Tool calls do turno:* os pedidos do modelo; se vierem várias de uma vez, a decisão do segundo pedido foi tomada antes de existir o resultado do primeiro (caixa vermelha de baixo).
- *Executar a tool no código:* o código roda cada tool; quando ela muda algo fora da conversa, como abrir um chamado, a falta de trava no código vira dano real (caixa "Efeito colateral sem trava").
- *Resultado volta ao histórico:* dados ou erro entram na conversa e viram a base da próxima decisão do modelo.
- *Limite de turnos ou de gasto:* cada turno é contado; dentro do limite o laço volta ao modelo (seta "dentro do limite") e, ao passar dele, o laço termina sem resposta final (caixa "Estouro").
- *Resposta final:* o texto sem tool call, entregue ao cliente.

## Trade-offs e Armadilhas Comuns

- A regra geral é a mais simples possível: procure a solução mais simples e só aumente a complexidade quando precisar, o que pode significar nem montar um agente. [[19]](https://www.anthropic.com/research/building-effective-agents) Para muitas aplicações, uma única chamada ao modelo, com recuperação de contexto e exemplos, já basta. [[20]](https://www.anthropic.com/research/building-effective-agents) Na primeira mensagem de Marina, o laço custou 845 tokens de entrada contra 460 do workflow.
- O preço do agente é latência e custo em troca de desempenho. [[21]](https://www.anthropic.com/research/building-effective-agents) Há ainda o risco de erros se acumularem, e a recomendação é testar em ambientes isolados (*sandbox*) e com proteções. [[22]](https://www.anthropic.com/research/building-effective-agents) [[23]](https://www.anthropic.com/research/building-effective-agents) Nos testes, o erro foi um chamado aberto para um pedido entregue, sem aparecer na resposta ao cliente.
- Tool com efeito colateral dentro do laço pede cuidado extra: o modelo pode decidir antes de ver o resultado. Uma trava no código (executar só a primeira chamada de cada turno) evitou o chamado indevido, mas o modelo pequeno não se recuperou. Para ações que mudam o mundo, o desenho mais seguro é código ou aprovação humana no passo da ação, assunto do card de human-in-the-loop, e não esperar que o modelo se comporte.
- Um laço sem limite não é seguro. Defina `max_turns` e, quando o SDK oferecer, um teto de gasto, e trate o estouro como caso normal (uma resposta alternativa, retomar depois), não como bug. Lembre que no SDK da Anthropic o padrão é não ter limite. [[11]](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Frameworks costumam esconder o prompt e a resposta crus, o que dificulta depurar, e podem tornar tentador adicionar complexidade sem necessidade. [[24]](https://www.anthropic.com/research/building-effective-agents) A Anthropic sugere começar chamando a API do modelo direto. [[25]](https://www.anthropic.com/research/building-effective-agents) A OpenAI formula o mesmo critério: use a API direta quando você quer controlar o laço, o despacho das tools e o estado, [[26]](https://openai.github.io/openai-agents-python/) e o SDK quando quer que o ambiente de execução do SDK cuide dos turnos, da execução, das proteções, das transferências e das sessões. [[27]](https://openai.github.io/openai-agents-python/)
- Os resultados do experimento valem para dois modelos pequenos, em português, com três tools e poucas mensagens. Com modelos de fronteira o laço tende a se comportar de outro jeito, e o único modo de saber é medir no seu caso, com um conjunto de mensagens de teste e os efeitos colaterais que importam, como o card de golden set vai mostrar.

## Termos Novos

- **Agente** — sistema em que o modelo dirige o próprio processo e o uso de tools, decidindo a cada passo o que fazer em seguida.
- **Laço do agente** — ciclo em que o modelo produz uma saída, o código executa as tool calls pedidas e devolve os resultados, até o modelo responder sem pedir nenhuma tool.
- **Turno** — uma passada completa pelo laço do agente: a saída do modelo e, se houver, a execução das tool calls que ela pediu.
- **SDK** — biblioteca que um fornecedor de modelos oferece para montar aplicações, no caso de agentes, com o laço, as tools e os limites já prontos.
- **Workflow** — sistema em que o modelo e as tools são orquestrados por caminhos de código definidos de antemão.
- **Efeito colateral** — mudança que uma tool provoca fora da conversa (abrir um chamado, enviar um e-mail), e que descartar a resposta do modelo não desfaz.
- **max_turns** — limite de turnos do laço do agente; ao passar dele, o laço termina com um erro de limite em vez de uma resposta final.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina precisa tratar mensagens do tipo "se o pedido estiver atrasado, abra um chamado". Ela deve construir um agente ou escrever os passos em código? Quando um agente passa a valer o custo?

   *Resposta:* Para essas mensagens, os passos em código: consultar cada pedido, comparar o status com "atrasado" e abrir o chamado só nesse caso. Rodado sobre os pedidos das três mensagens com condicional, esse código abriu chamado só para o 6120 e para nenhum no caso do 5307, sem depender de modelo. A Anthropic diz que workflows dão previsibilidade e consistência em tarefas bem definidas, [[16]](https://www.anthropic.com/research/building-effective-agents) e que agentes servem a problemas abertos, em que é difícil ou impossível prever o número de passos. [[17]](https://www.anthropic.com/research/building-effective-agents) Um agente começa a valer o custo quando a quantidade de consultas varia, como no cliente que escreve "o pedido chegou quebrado, o que eu faço?" (ilustração, não testada). O preço é latência e custo, [[21]](https://www.anthropic.com/research/building-effective-agents) além do risco de erros se acumularem. [[22]](https://www.anthropic.com/research/building-effective-agents)

2. *Pergunta (falha ou armadilha):* No teste de Marina, o pedido 5307, que já estava entregue, recebeu um chamado indevido. Por que isso aconteceu, o que ela tentou para corrigir, o que funcionou parcialmente e qual o custo dessa correção?

   *Resposta:* O modelo pediu `consultar_pedido` e `abrir_chamado` no mesmo turno, antes de ver que o pedido estava entregue, então o "se estiver" foi decidido sem o resultado, e a resposta final nem citou o chamado. Marina tentou um prompt de sistema pedindo uma ferramenta por vez, e o modelo repetiu as mesmas duas chamadas. Depois mudou o código para executar só a primeira tool call de cada turno, o que evitou o chamado indevido do 5307. O custo é que o modelo não reagiu ao erro das chamadas descartadas: para o 6120 não abriu o chamado devido, e na mensagem dos dois pedidos consultou só o 4821. A Anthropic recomenda testar esses sistemas em ambientes isolados e com proteções. [[23]](https://www.anthropic.com/research/building-effective-agents)

3. *Pergunta (número ou aplicação):* Na mensagem "Cadê meu pedido 4821?", o laço de Marina usou 2 turnos e 845 tokens de entrada. Compare com o workflow e diga o que aconteceria no SDK da Anthropic se ela fixasse o limite de turnos em 1 e qual é o padrão desse limite.

   *Resposta:* O laço usou 385 tokens de entrada no primeiro turno e 460 no segundo, porque o histórico é reenviado a cada volta. O workflow, com a consulta feita em código e o modelo só redigindo, usou uma chamada ao modelo (460 tokens) e produziu o mesmo texto, em 17,6 segundos contra 28,5 (execução única na CPU, tempos só indicativos). No SDK da Anthropic o turno final, só com texto, também conta no limite, e sem ele o laço termina com um erro de limite e sem resposta final. [[12]](https://code.claude.com/docs/en/agent-sdk/agent-loop) Com o limite em 1, uma tarefa como a de Marina terminaria sem resposta final. O padrão desse limite é não haver limite. [[11]](https://code.claude.com/docs/en/agent-sdk/agent-loop)

## Referências

1. Anthropic. *Building effective agents*, seção What are agents?. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
2. Anthropic. *Building effective agents*, seção Agents. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
3. Anthropic. *How the agent loop works*, seção Turns and messages. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-13).
4. Anthropic. *How the agent loop works*, seção Turns and messages. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-13).
5. Anthropic. *Building effective agents*, seção What are agents?. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
6. OpenAI. *Running agents*, seção The agent loop. https://openai.github.io/openai-agents-python/running_agents/ (acesso em 2026-12-13).
7. OpenAI. *Running agents*, seção The agent loop (nota). https://openai.github.io/openai-agents-python/running_agents/ (acesso em 2026-12-13).
8. Anthropic. *How the agent loop works*, seção The context window (tabela, Conversation history). https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-13).
9. Anthropic. *Building effective agents*, seção Agents. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
10. Anthropic. *How the agent loop works*, seção Parallel tool execution. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-13).
11. Anthropic. *How the agent loop works*, seção Turns and budget (tabela, Max turns, padrão No limit). https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-13).
12. Anthropic. *How the agent loop works*, seção Turns and messages (contagem de turnos). https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-13).
13. OpenAI. *Running agents*, seção sobre exceções (MaxTurnsExceeded). https://openai.github.io/openai-agents-python/running_agents/ (acesso em 2026-12-13).
14. Anthropic. *Building effective agents*, seção Agents. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
15. Anthropic. *How the agent loop works*, seção Turns and budget (tabela, Max budget). https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-13).
16. Anthropic. *Building effective agents*, seção When (and when not) to use agents. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
17. Anthropic. *Building effective agents*, seção Agents (When to use agents). https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
18. Anthropic. *Building effective agents*, Appendix 1, A. Customer support. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
19. Anthropic. *Building effective agents*, seção When (and when not) to use agents. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
20. Anthropic. *Building effective agents*, seção When (and when not) to use agents. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
21. Anthropic. *Building effective agents*, seção When (and when not) to use agents. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
22. Anthropic. *Building effective agents*, seção Agents (When to use agents). https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
23. Anthropic. *Building effective agents*, seção Agents (When to use agents). https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
24. Anthropic. *Building effective agents*, seção When and how to use frameworks. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
25. Anthropic. *Building effective agents*, seção When and how to use frameworks. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-13).
26. OpenAI. *OpenAI Agents SDK*, seção Agents SDK or Responses API?. https://openai.github.io/openai-agents-python/ (acesso em 2026-12-13).
27. OpenAI. *OpenAI Agents SDK*, seção Agents SDK or Responses API?. https://openai.github.io/openai-agents-python/ (acesso em 2026-12-13).
