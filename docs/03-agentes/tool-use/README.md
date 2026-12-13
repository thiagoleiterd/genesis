---
status: verificado
etapas_criticas: [pergunta, modelo, tool call, validar argumentos, executar a tool, tool result, resposta]
resumo_modulo: "Como o modelo passa de escrever texto a pedir ações: ele devolve qual tool chamar e com quais argumentos, o código valida, executa e devolve o resultado. Mostra o laço de ida e volta, por que o modelo às vezes só promete chamar, como tratar chamadas inválidas e o custo em tokens de cada tool."
revisar_em: 2027-06-11
---

# Tool use

## Definição

**Tool use** (também chamado de *function calling* ou *tool calling*, "chamada de função") é o contrato em que o modelo, em vez de só escrever texto, devolve um pedido estruturado para usar uma **tool** (ferramenta): uma operação que o desenvolvedor define e descreve para o modelo, com nome, descrição e um [schema](../../01-fundamentos/structured-output/README.md) dos parâmetros que ela aceita. [[3]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) O modelo nunca executa nada sozinho: ele emite o pedido, o código da aplicação executa a operação e o resultado volta para a conversa. [[1]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) Esse recurso é o que abre caminho para o modelo consultar dados e agir, e vale tanto para a Anthropic quanto para a OpenAI, que também usa o nome *function calling*. [[2]](https://platform.openai.com/docs/guides/function-calling) O pedido do modelo é a **tool call** (chamada da tool), com o nome da tool e os **argumentos** (os valores que ele escolheu para os parâmetros), e a resposta do código é o **tool result**.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), quer que o assistente de suporte responda "cadê meu pedido?" com dados reais, e não com um texto genérico. Ela escreve uma função Python `consultar_pedido(pedido_id)`, que lê o status de um pedido (a base de teste tem os pedidos 4821, em transporte, e 5307, entregue), e a descreve para o modelo como uma tool.

```python
consultar_pedido_tool = {
    'type': 'function',
    'function': {
        'name': 'consultar_pedido',
        'description': (
            'Consulta o status de um pedido da loja pelo código numérico de 4 dígitos. '
            'Use quando o cliente perguntar onde está ou se chegou um pedido. '
            'Devolve status, previsão de entrega e transportadora. Não altera nem cancela o pedido.'
        ),
        'parameters': {
            'type': 'object',
            'properties': {'pedido_id': {'type': 'string', 'description': 'Código do pedido, com 4 dígitos'}},
            'required': ['pedido_id'],
            'additionalProperties': False,
        },
    },
}
```

Sem acesso a uma API paga, o experimento foi executado em 2026-12-13 na CPU com um modelo aberto pequeno, o `Qwen2.5-1.5B-Instruct`, escolhido porque o formato de tool call dele é público, e rodado sem sorteio (sempre o token mais provável, como no card de [temperatura](../../01-fundamentos/temperatura-e-top-p/README.md)), com Python 3.11.15, `transformers` 5.27.1 e `torch` 2.15.0. Um modelo de 1,5 bilhão de parâmetros é bem menos capaz do que os modelos de fronteira, então os números abaixo mostram o mecanismo e não a taxa de acerto que Marina teria na produção. Ela testou 12 mensagens de cliente: 6 com o código do pedido, 3 sem código e 3 fora do assunto, e anotou se o modelo devolveu uma tool call correta (a chamada certa é nenhuma nos casos sem código, em que o certo é pedir o dado, e nos fora do assunto). Na primeira tentativa, com o prompt de sistema dela ("Você é o assistente de suporte da loja. Responda em português."), e depois sem prompt de sistema próprio:

| Tipo de mensagem | Com o prompt de sistema dela | Sem prompt de sistema próprio |
| --- | --- | --- |
| Com código (6) | 2 chamadas corretas, 4 sem chamada | 6 chamadas corretas |
| Sem código (3) | 0 chamadas (certo) | 0 chamadas (certo) |
| Fora do assunto (3) | 0 chamadas (certo) | 0 chamadas (certo) |

Com o prompt dela, "Cadê meu pedido 4821?" recebeu "precisamos saber qual é o código do pedido", mesmo com o código na frase, e "Meu pedido 5307 está atrasado?" recebeu um texto que começa com "Peço desculpas pela sua preocupação. Vou verificar o status do seu pedido 5307 para você.", mas sem chamada nenhuma. Na configuração que funcionou, o modelo respondeu à primeira pergunta com exatamente isto, e o código de Marina fez o resto:

```text
modelo> <tool_call>{"name": "consultar_pedido", "arguments": {"pedido_id": "4821"}}</tool_call>
código  executa a função -> {"status": "em transporte", "previsao": "2026-12-18", "transportadora": "Rapidex"}
modelo> Seu pedido com código 4821 está em transporte. Ele deve chegar até o dia 18/12/2026. A transportadora é Rapidex.
```

A definição da tool também tem custo: com ela, a entrada do modelo passou de 39 para 258 tokens (219 a mais) em uma pergunta de uma linha. Isso deixa Marina com três perguntas: o que exatamente o código precisa fazer entre a chamada e a resposta, por que o modelo prometeu consultar e não consultou, e o que fazer quando a chamada vem errada.

## Como Funciona na Prática

O laço que Marina escreveu segue o que a documentação da Anthropic descreve: o modelo pede, o código executa, o código devolve e o modelo continua. [[4]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works)

```python
mensagens = [{'role': 'user', 'content': 'Cadê meu pedido 4821?'}]
for _ in range(4):  # limite de passos
    texto = modelo.gerar(mensagens, tools=[consultar_pedido_tool])
    chamadas = extrair_chamadas(texto)
    if not chamadas:
        break  # sem tool call: é a resposta final
    mensagens.append({'role': 'assistant', 'content': texto})
    for chamada in chamadas:
        resultado = executar(chamada)  # valida os argumentos, roda a função, devolve texto
        mensagens.append({'role': 'tool', 'content': resultado})
```

Cada volta reenvia o histórico inteiro mais o pedido do modelo e o resultado: no teste, a entrada subiu de 258 para 333 tokens entre a chamada e a resposta final. O papel `tool` do código é o formato de mensagens usado no teste. Na da Anthropic, cada pedido do modelo traz um `id` que serve para casar o resultado com a chamada, [[5]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) o resultado precisa vir imediatamente depois do pedido, sem outras mensagens no meio, [[6]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) e o laço termina quando o modelo para por qualquer motivo diferente de pedir uma tool, seja por ter dado a resposta final ou por outro motivo que a aplicação deve tratar. [[7]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) O `if not chamadas: break` do código de Marina é essa saída, e é o ponto fraco do primeiro experimento: quando o modelo escreve "vou verificar" sem emitir a chamada, o laço entende que aquela é a resposta final e o cliente fica esperando.

Quem decide se há tool call é o modelo, a cada turno: com a configuração padrão, ele escolhe entre chamar uma tool ou responder direto. [[8]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) Essa fronteira pode ser orientada pelo prompt de sistema, [[9]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) e, para exigir uma chamada em vez de depender do prompt, a API da Anthropic tem o parâmetro **tool_choice**, que serve para exigir a chamada. [[10]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) Há uma ressalva: nem todo modelo aceita forçar a chamada. Para o Claude Opus 5.5, por exemplo, as opções que forçam uma tool devolvem erro 400, e só as opções `auto` e `none` funcionam. [[11]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) A diferença entre as duas colunas da tabela (2 contra 6 chamadas corretas) veio só da mudança do prompt de sistema, e este doc não investigou o motivo. A lição prática é que a taxa de chamadas corretas é um comportamento do par modelo mais prompt, e se mede com um conjunto de mensagens de teste, como o card de golden set vai mostrar. Os casos sem código também importam: quando falta um parâmetro obrigatório, o modelo pode pedir o dado ou inventar um valor. Segundo a Anthropic, o Claude Opus tem muito mais chance de perceber a falta e perguntar, enquanto o Claude Sonnet pode perguntar, mas também pode inferir um valor plausível. [[12]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) O Qwen pediu o código nas três mensagens sem código, o que é o comportamento certo, mas o doc não afirma que isso se repita em outros modelos.

A descrição da tool é o que o modelo lê para decidir. A documentação da Anthropic afirma que descrições detalhadas são o fator mais importante para o desempenho de uma tool, [[13]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) e a Marina seguiu isso: a descrição diz o que a tool faz, quando usar, o que devolve e o que não faz (não altera nem cancela). A OpenAI acrescenta que o código deve assumir o que puder, sem pedir ao modelo valores que a aplicação já sabe, como o código do pedido de um menu anterior. [[14]](https://platform.openai.com/docs/guides/function-calling)

O código também precisa ser tolerante com o que chega. Marina escreveu cinco chamadas inválidas à mão, para ilustrar, e passou todas pelo validador do schema (a biblioteca `jsonschema`) e pela função:

| Chamada | Resultado devolvido ao modelo |
| --- | --- |
| sem `pedido_id` | `ERRO de argumentos: 'pedido_id' is a required property` |
| `pedido_id` como número (4821) | `ERRO de argumentos: 4821 is not of type 'string'` |
| campo extra `urgente` | `ERRO de argumentos: Additional properties are not allowed ('urgente' was unexpected)` |
| tool `cancelar_pedido`, que não existe | `ERRO: a ferramenta cancelar_pedido não existe` |
| pedido `0000`, que passa no schema mas não existe | `ERRO: pedido 0000 não encontrado; confira o código com o cliente` |

Segundo a Anthropic, uma chamada inválida costuma indicar que faltou informação para o modelo, e o melhor remédio durante o desenvolvimento é repetir o pedido com descrições mais detalhadas. [[15]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) Para eliminar chamadas inválidas, ela oferece o *strict tool use*, que garante que as entradas sigam o schema. [[16]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) Com um modelo que não tem esse recurso, a validação no código é a defesa. O erro volta para o modelo como resultado da tool, e o modelo pode tentar de novo, o que pede um limite de tentativas no laço. [[17]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) A mensagem de erro importa: a recomendação é escrever erros instrutivos, que digam o que deu errado e o que tentar, em vez de um "falhou" genérico. [[18]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) Foi o que ocorreu com o pedido 9999: o código devolveu "pedido 9999 não encontrado; confira o código com o cliente" e o modelo respondeu que o pedido não foi encontrado e que o cliente devia verificar o código, sem inventar um status. A OpenAI recomenda ainda fixar um prazo e um número máximo de chamadas para a tarefa inteira, contando cada uma antes de executá-la. [[19]](https://platform.openai.com/docs/guides/function-calling) O `range(4)` do código de Marina é a versão mínima disso.

O custo das tools aparece na entrada. As definições entram na janela de contexto e são cobradas como tokens de entrada, [[20]](https://platform.openai.com/docs/guides/function-calling) e a Anthropic acrescenta um prompt de sistema próprio de tool use quando há tools na requisição. [[21]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) Esse acréscimo é de 286 tokens para o Claude Opus 5.5 com a escolha automática de tools, número de 2026-12-13 que muda de modelo para modelo. [[22]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) No teste de Marina, medido com o tokenizador do Qwen, a entrada de uma pergunta de uma linha foi de 39 tokens sem tools para 258 com uma tool (219 a mais) e 406 com duas (367 a mais), porque a segunda tool, `abrir_chamado`, custou mais 148. A OpenAI sugere manter menos de 20 funções disponíveis no início de um turno, uma recomendação flexível. [[23]](https://platform.openai.com/docs/guides/function-calling)

## Diagrama

![Como o tool use funciona: a pergunta do cliente chega ao modelo com as definições das tools; o modelo emite uma tool call com nome e argumentos; o código valida os argumentos no schema, executa a tool e devolve o tool result ao histórico, e o modelo volta a decidir até responder sem tool call; os riscos são o modelo prometer sem chamar, a chamada inválida, o resultado não confiável e o laço sem limite de passos](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue uma pergunta de cliente da loja de Marina até a resposta:

- *Pergunta do cliente:* a mensagem que chega, como "Cadê meu pedido 4821?", enviada ao modelo junto com as definições das tools.
- *O modelo lê as tools e decide:* a cada volta ele escolhe entre responder direto (seta para a resposta final) ou pedir uma tool; se escrever "vou verificar" sem emitir a chamada, cai na caixa vermelha de cima, e o laço trata o texto como resposta final.
- *Tool call:* o pedido estruturado com o nome da tool e os argumentos; o modelo só pede, não executa nada.
- *Validar argumentos no schema:* o código confere campos obrigatórios, tipos e campos extras antes de agir; um erro vira mensagem instrutiva para o modelo (caixa "Chamada inválida").
- *Executar a tool no código:* a função roda e devolve dados ou um erro; sem um limite de passos o laço pode se repetir sem fim.
- *Tool result volta ao histórico:* o resultado entra na conversa e o modelo decide de novo (seta "nova volta"); como o conteúdo vem de fora, ele é tratado como não confiável.
- *Resposta final:* o texto sem tool call, que o laço entrega ao cliente.

## Trade-offs e Armadilhas Comuns

- Colar os dados no prompt serve quando já se sabe de antemão quais dados a conversa vai precisar. No caso de Marina isso não vale: o pedido que importa só aparece na mensagem do cliente, e o prompt teria de carregar a base inteira de pedidos. A tool busca só o pedido citado, ao custo dos 219 tokens de definição e de uma volta extra.
- Tool use serve para ações com efeito colateral (enviar um e-mail, gravar um arquivo, atualizar um registro) e para dados que o modelo não tem, como o status do pedido. [[24]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) Cada chamada é pelo menos uma volta extra, e em tarefas leves a latência da chamada pode dominar a resposta. [[25]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) Quando o modelo responde só com o que aprendeu (traduzir, resumir, uma pergunta de conhecimento geral), não há nada para executar. [[26]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) As perguntas "Qual a capital da França?" e "Quanto é 12 vezes 7?" do teste de Marina foram respondidas direto, sem tool.
- Não confie que o modelo vai chamar a tool só porque ela existe. No teste, com o prompt de sistema dela, 4 das 6 mensagens com código não geraram chamada, e uma delas prometeu "Vou verificar o status do seu pedido" sem chamar a tool O laço de Marina trata isso como resposta final. Meça o comportamento com mensagens de teste e, se o modelo aceitar, use `tool_choice` quando a chamada for obrigatória; quando não aceitar, a alternativa é orientar pelo prompt e validar no código.
- O argumento que o modelo escolhe é uma entrada não confiável: valide no código antes de executar, principalmente para tools que escrevem. A tool de Marina só lê, e `abrir_chamado` precisaria de limites de permissão, que são assunto de um card de segurança.
- O resultado de uma tool também é não confiável: ele pode trazer conteúdo de fontes fora do seu controle, como páginas da web, e-mails e arquivos enviados por usuários, e é por isso que a Anthropic orienta tratar esse conteúdo como não confiável. [[27]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) O card de prompt injection tratará o risco com detalhe.
- Cada tool a mais custa tokens (148 no caso de `abrir_chamado`) e confunde a escolha do modelo. Junte tools que são sempre chamadas em sequência, deixe o código preencher o que já sabe e mantenha poucas tools por turno.
- O modelo pode pedir várias tools de uma vez. [[28]](https://platform.openai.com/docs/guides/function-calling) O laço de Marina trata cada chamada em ordem, mas uma aplicação real precisa devolver um resultado para cada chamada e decidir se as executa em paralelo.
- O teste foi feito com um modelo pequeno, em português, com uma tool e 12 mensagens. A taxa de chamadas corretas de um modelo de fronteira será diferente, e o único jeito de saber é medir no seu caso.

## Termos Novos

- **Tool use** — contrato em que o modelo devolve o pedido estruturado de uma operação (nome da tool e argumentos), o código executa e o resultado volta à conversa; também chamado de function calling.
- **Tool** — operação que o desenvolvedor define para o modelo, com nome, descrição e schema dos parâmetros.
- **Tool call** — pedido que o modelo emite para usar uma tool, com o nome dela e os argumentos escolhidos.
- **Argumentos** — valores que o modelo escolhe para os parâmetros da tool numa tool call.
- **Tool result** — resposta que o código devolve ao modelo depois de executar a tool, incluindo mensagens de erro.
- **tool_choice** — parâmetro da API que permite exigir que o modelo chame uma tool, em vez de deixar a escolha para ele; nem todo modelo aceita.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina quer que o assistente responda "cadê meu pedido?" com dados reais. Ela deve usar tool use ou colar os dados no prompt? Quando tool use não vale a pena e o que ele custa?

   *Resposta:* Marina deve usar tool use, porque o pedido que importa só aparece na mensagem do cliente e colar os dados exigiria carregar a base inteira de pedidos no prompt; colar só serve quando se sabe de antemão quais dados a conversa vai precisar. Com a tool, o modelo emite a chamada com o código, o código executa e devolve status, previsão e transportadora. O custo é de 219 tokens a mais na entrada de uma pergunta de uma linha (de 39 para 258) e de pelo menos uma volta extra, e em tarefas leves a latência dessa volta pode dominar a resposta. [[25]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) Tool use também não vale a pena quando o modelo responde só com o que aprendeu, como traduzir ou resumir. [[26]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works)

2. *Pergunta (falha ou armadilha):* Com o prompt de sistema de Marina, a pergunta "Meu pedido 5307 está atrasado?" recebeu um "vou verificar" e nada aconteceu. Por que o cliente ficaria esperando, como evitar isso e o que se sabe sobre a causa?

   *Resposta:* O laço trata qualquer resposta sem tool call como resposta final (`if not chamadas: break`), então o texto prometendo verificar foi entregue ao cliente como se fosse a resposta. [[7]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) No teste, 4 das 6 mensagens com código ficaram sem chamada com o prompt dela, contra 6 de 6 sem prompt de sistema próprio, e a causa não foi investigada. A defesa é medir o comportamento com mensagens de teste, orientar a fronteira pelo prompt de sistema [[9]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) e, nos modelos que aceitam, exigir a chamada com `tool_choice`. [[10]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) Em modelos como o Claude Opus 5.5, as opções que forçam a chamada devolvem erro 400, e a saída é o prompt mais a validação no código. [[11]](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)

3. *Pergunta (número ou aplicação):* Marina adicionou a tool `abrir_chamado`. Quantos tokens de entrada a mais ela paga por pergunta de uma linha, em relação a não ter tools, e qual o efeito de ter dezenas de tools?

   *Resposta:* A entrada de uma pergunta de uma linha foi de 39 tokens sem tools para 406 com as duas, 367 a mais: 219 da primeira tool e 148 de `abrir_chamado`. As definições entram na janela de contexto e são cobradas como tokens de entrada. [[20]](https://platform.openai.com/docs/guides/function-calling) Cada tool a mais soma tokens e dificulta a escolha do modelo, por isso convém juntar tools chamadas sempre em sequência, deixar o código preencher o que já sabe e manter poucas tools por turno; a OpenAI sugere menos de 20 funções no início de um turno, como recomendação flexível. [[23]](https://platform.openai.com/docs/guides/function-calling)

## Referências

1. Anthropic. *How tool use works*, seção The tool-use contract. https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works (acesso em 2026-12-13).
2. OpenAI. *Function calling*, parágrafo de abertura. https://platform.openai.com/docs/guides/function-calling (acesso em 2026-12-13).
3. Anthropic. *Define tools*, seção Specifying client tools. https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (acesso em 2026-12-13).
4. Anthropic. *How tool use works*, seção The agentic loop (client tools). https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works (acesso em 2026-12-13).
5. Anthropic. *Handle tool calls*, seção Handling results from client tools (id). https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (acesso em 2026-12-13).
6. Anthropic. *Handle tool calls*, seção Handling results from client tools (requisitos de formato). https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (acesso em 2026-12-13).
7. Anthropic. *How tool use works*, seção The agentic loop (client tools) (saída do laço). https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works (acesso em 2026-12-13).
8. Anthropic. *Tool use with Claude*, seção When Claude uses tools. https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (acesso em 2026-12-13).
9. Anthropic. *Tool use with Claude*, seção When Claude uses tools (prompt de sistema). https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (acesso em 2026-12-13).
10. Anthropic. *Tool use with Claude*, seção When Claude uses tools (tool_choice). https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (acesso em 2026-12-13).
11. Anthropic. *Define tools*, seção Controlling Claude’s output (Forcing tool use). https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (acesso em 2026-12-13).
12. Anthropic. *Tool use with Claude*, seção When required parameters are missing. https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (acesso em 2026-12-13).
13. Anthropic. *Define tools*, seção Best practices for tool definitions. https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (acesso em 2026-12-13).
14. OpenAI. *Function calling*, seção Best practices for defining functions (item 3). https://platform.openai.com/docs/guides/function-calling (acesso em 2026-12-13).
15. Anthropic. *Handle tool calls*, seção Handling errors with is_error (chamada inválida). https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (acesso em 2026-12-13).
16. Anthropic. *Handle tool calls*, seção Handling errors with is_error (strict tool use). https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (acesso em 2026-12-13).
17. Anthropic. *Handle tool calls*, seção Handling errors with is_error (limite de tentativas). https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (acesso em 2026-12-13).
18. Anthropic. *Handle tool calls*, seção Handling errors with is_error (erros instrutivos). https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (acesso em 2026-12-13).
19. OpenAI. *Function calling*, seção The tool calling flow (limites). https://platform.openai.com/docs/guides/function-calling (acesso em 2026-12-13).
20. OpenAI. *Function calling*, seção Token Usage. https://platform.openai.com/docs/guides/function-calling (acesso em 2026-12-13).
21. Anthropic. *Tool use with Claude*, seção Pricing (prompt de sistema de tool use). https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (acesso em 2026-12-13).
22. Anthropic. *Tool use with Claude*, seção Pricing (tabela de tokens por modelo). https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (acesso em 2026-12-13).
23. OpenAI. *Function calling*, seção Best practices for defining functions (item 4). https://platform.openai.com/docs/guides/function-calling (acesso em 2026-12-13).
24. Anthropic. *How tool use works*, seção When to use tools (and when not to) (quando usar). https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works (acesso em 2026-12-13).
25. Anthropic. *How tool use works*, seção When to use tools (and when not to) (latência). https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works (acesso em 2026-12-13).
26. Anthropic. *How tool use works*, seção When to use tools (and when not to) (quando não usar). https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works (acesso em 2026-12-13).
27. Anthropic. *Handle tool calls*, seção Handling results from client tools (conteúdo não confiável). https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (acesso em 2026-12-13).
28. OpenAI. *Function calling*, seção Parallel function calling. https://platform.openai.com/docs/guides/function-calling (acesso em 2026-12-13).
