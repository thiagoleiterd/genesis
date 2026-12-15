# 06 · Segurança

Como evitar que o sistema seja manipulado ou vaze dados: prompt injection, permissões mínimas em ferramentas, guardrails e dados pessoais.

![Mapa do módulo Segurança](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Prompt injection](prompt-injection/README.md) | R1 | verificado | Prompt injection altera o comportamento do modelo quando instruções maliciosas chegam misturadas a dados — direto no chat ou indireto em páginas e tool results. Mostra por que não há filtro perfeito e por que a defesa é limitar privilégios e ações de alto risco no código. |
| [Permissões de tools](permissoes-de-tools/README.md) | R3 | verificado | Cada tool do agente deve exigir escopos OAuth mínimos no token do usuário; o código autoriza antes de executar, não o modelo. Liga MCP, tool use e barreira de privilégio com step-up e resposta insufficient_scope. |
| [Guardrails](guardrails/README.md) | R2 | verificado | Guardrails são validações determinísticas antes e depois do modelo — escopo, formato, toxicidade ou XSS — para barrar entradas fora de política e saídas perigosas antes de tools, SQL ou HTML. Complementam, não substituem, barreiras contra prompt injection. |
| [PII](pii/README.md) | R3 | verificado | PII em mensagens de suporte vaza para prompts, logs e índices; detectar e mascarar antes do LLM e da gravação reduz exposição. Usa fluxo estilo Presidio com aviso de que automação não é completa. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

O card de [prompt injection](prompt-injection/README.md) mostra por que instruções maliciosas competem com o prompt do sistema e por que a defesa principal é limitar privilégios no código.

[Guardrails](guardrails/README.md) acrescenta validação determinística na entrada e na saída do modelo — escopo, formato e XSS — sem substituir essa barreira.

[Permissões de tools](permissoes-de-tools/README.md) amarra cada tool a escopos OAuth mínimos no host e no MCP, e [PII](pii/README.md) trata detecção e mascaramento antes de prompts, inferência e logs.
