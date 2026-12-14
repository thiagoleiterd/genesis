# 03 · Agentes

Como o modelo passa de responder a agir: chamar ferramentas, decidir passos em loop, coordenar subagentes, padronizar integrações (MCP), usar fluxos fixos e pedir aprovação humana.

![Mapa do módulo Agentes](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Tool use](tool-use/README.md) | R1 | verificado | Como o modelo passa de escrever texto a pedir ações: ele devolve qual tool chamar e com quais argumentos, o código valida, executa e devolve o resultado. Mostra o laço de ida e volta, por que o modelo às vezes só promete chamar, como tratar chamadas inválidas e o custo em tokens de cada tool. |
| [Agentes](agentes/README.md) | R1 | verificado | O que é um agente: o modelo decidindo o próximo passo em um laço de tool calls até terminar. Mostra o laço turno a turno, onde ele quebra com modelos pequenos (decisões tomadas antes do resultado, ações com efeito colateral), por que limitar turnos e gasto, e quando um workflow em código é a escolha melhor. |
| Multi-agente | R3 | a fazer | — |
| MCP | R2 | a fazer | — |
| Workflows | R2 | a fazer | — |
| Human-in-the-loop | R3 | a fazer | — |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

O [Tool use](tool-use/README.md) é o contrato de uma volta: o modelo pede uma tool, o código valida, executa e devolve o resultado. O [Agentes](agentes/README.md) é esse contrato repetido em laço, com o próprio modelo decidindo, a cada turno, se pede outra tool ou responde. Por isso os erros do primeiro (um pedido que o modelo promete e não faz, argumentos inválidos, resultados não confiáveis) reaparecem no segundo multiplicados pelo número de turnos, e o que era um custo em tokens vira também um risco de ação, como o chamado aberto para um pedido já entregue. O limite de turnos e a trava de execução no código são as defesas do segundo, e a escolha entre um agente e um workflow em código define o resto do módulo: o MCP padroniza como as tools são oferecidas, os workflows fixam os passos quando eles são conhecidos, o multi-agente divide o trabalho entre vários laços e o human-in-the-loop coloca uma pessoa na decisão das ações que mudam o mundo.
