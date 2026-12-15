# 03 · Agentes

Como o modelo passa de responder a agir: chamar ferramentas, decidir passos em loop, coordenar subagentes, padronizar integrações (MCP), usar fluxos fixos e pedir aprovação humana.

![Mapa do módulo Agentes](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Tool use](tool-use/README.md) | R1 | verificado | Como o modelo passa de escrever texto a pedir ações: ele devolve qual tool chamar e com quais argumentos, o código valida, executa e devolve o resultado. Mostra o laço de ida e volta, por que o modelo às vezes só promete chamar, como tratar chamadas inválidas e o custo em tokens de cada tool. |
| [Agentes](agentes/README.md) | R1 | verificado | O que é um agente: o modelo decidindo o próximo passo em um laço de tool calls até terminar. Mostra o laço turno a turno, onde ele quebra com modelos pequenos (decisões tomadas antes do resultado, ações com efeito colateral), por que limitar turnos e gasto, e quando um workflow em código é a escolha melhor. |
| [Multi-agente](multi-agente/README.md) | R3 | verificado | Multi-agente divide o trabalho: um orquestrador delega a workers com contextos menores em vez de um único laço inchado. Mostra orquestrador-workers, custo de coordenação e quando não fragmentar demais. |
| [MCP](mcp/README.md) | R2 | verificado | MCP padroniza como um host expõe tools de servidores externos via JSON-RPC: handshake, tools/list, mapeamento de schema para o modelo e tools/call. Mostra o laço com mock stdio, a diferença para tool use embutida e os riscos de executar código remoto. |
| [Workflows](workflows/README.md) | R2 | verificado | Workflow fixa os passos em código e usa o modelo só onde o texto importa: roteamento, consultas determinísticas, redação e retry por passo com log replayável. Contrasta com o laço do agente e abre espaço para execução durável. |
| [Human-in-the-loop](human-in-the-loop/README.md) | R3 | verificado | Human-in-the-loop pausa antes de ações irreversíveis: mostra o que será feito, espera aprovação e só então executa, com registro. Liga workflows duráveis a supervisão humana exigida em alto risco. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

O [Tool use](tool-use/README.md) é o contrato de uma volta: o modelo pede uma tool, o código valida, executa e devolve o resultado. O [Agentes](agentes/README.md) repete esse contrato em laço até o modelo parar; o [MCP](mcp/README.md) padroniza como tools externas entram no host via JSON-RPC.

Quando os passos são conhecidos, [Workflows](workflows/README.md) fixa roteamento e retries; quando a tarefa exige papéis separados e contexto enxuto, [Multi-agente](multi-agente/README.md) delega a workers. Ações irreversíveis passam por [Human-in-the-loop](human-in-the-loop/README.md) com checkpoint antes de executar.

Os erros de tool use (promessa sem chamada, argumentos inválidos) escalam com turnos e com servidores MCP não confiáveis; workflows e HITL são as respostas de previsibilidade e governança.
