---
status: verificado
etapas_criticas: [proposta de ação, checkpoint, revisão humana, aprovar ou rejeitar, executar ou abortar, registro]
resumo_modulo: "Human-in-the-loop pausa antes de ações irreversíveis: mostra o que será feito, espera aprovação e só então executa, com registro. Liga workflows duráveis a supervisão humana exigida em alto risco."
revisar_em: 2027-06-14
---

# Human-in-the-loop

## Definição

**Human-in-the-loop** (HITL, humano no loop) é o padrão em que o sistema pausa antes de uma ação sensível, mostra o que pretende fazer e só continua depois de uma decisão humana explícita — aprovar, rejeitar ou editar. [[1]](https://www.anthropic.com/research/building-effective-agents) Em grafos de execução, isso corresponde a um **checkpoint** (ponto de parada com estado salvo) que aguarda entrada externa antes de retomar — o mesmo papel dos checkpoints em que agentes pausam para feedback humano. [[1]](https://www.anthropic.com/research/building-effective-agents) Regulamentações tratam supervisão humana como requisito para sistemas de alto risco poderem ser vistos por pessoas durante o uso e até ignorar ou interromper saídas. [[3]](https://artificialintelligenceact.eu/article/14/) O mesmo princípio aparece no [MCP](../mcp/README.md), que recomenda humano capaz de negar invocações de tools. [[5]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

## Exemplo Real

Marina ligou HITL ao workflow de reembolso: o modelo pode propor `reembolsar`, mas o ERP só recebe a ordem após um operador aprovar.

`make example F=.cache/examples/human_in_the_loop.py` em 2026-12-14 (stdlib, Docker 256 MB, sem rede):

```json
{"resultado": "Reembolso de R$ 150.00 no pedido 6120 enviado.", "executed": true, "status": "approved", "log": ["checkpoint:aguardando", "human:approve"]}
```

O fluxo gravou `checkpoint:aguardando` antes da decisão simulada `human:approve`. Em produção, a pausa duraria horas (como `step.waitForEvent` no card de workflows); aqui a decisão veio na mesma execução para caber no runner.

## Como Funciona na Prática

A tool de reembolso não executa no momento da proposta: o estado `pending` segura o efeito colateral. O operador vê pedido, valor e motivo; se rejeitar, nada é debitado — alinhado à ideia de decidir não usar ou ignorar a saída do sistema. [[4]](https://artificialintelligenceact.eu/article/14/) Se aprovar, o código executa uma única vez e registra no log.

Motores de workflow e bibliotecas de grafos implementam esse checkpoint com estado persistido; o mock de Marina usa um dicionário, mas o contrato é o mesmo: duas fases (propor, retomar). Agentes autônomos também precisam de condições de parada além da aprovação humana, como limites de iteração. [[2]](https://www.anthropic.com/research/building-effective-agents) MCP reforça negação de tool invocations sensíveis. [[5]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

HITL não substitui auditoria nem limites de permissão: humanos cansados podem aprovar em lote. Combine com travas de valor máximo e registro imutável.

## Diagrama

![HITL: proposta de ação para no checkpoint, humano revisa e aprova ou rejeita, só então executa ou aborta, com registro](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Proposta de ação:* modelo ou workflow sugere tool com efeito colateral.
- *Checkpoint:* estado persistido, execução pausada.
- *Revisão humana:* operador lê parâmetros e risco.
- *Aprovar ou rejeitar:* decisão explícita.
- *Executar ou abortar:* efeito no mundo ou cancelamento.
- *Registro:* log para auditoria e métricas.

## Trade-offs e Armadilhas Comuns

- Latência: filas humanas viram gargalo; defina SLA e escalonamento.
- Pausa sem UI clara vira “botão morto”; mostre diff da ação e impacto financeiro.
- Aprovar tudo treina o time a ignorar — amostre revisões e meça rejeições.
- HITL em cada tool banal cansa; limite a pagar, apagar, enviar em massa e mudanças de permissão.

## Termos Novos

- **Human-in-the-loop** — padrão que exige decisão humana antes de continuar ações sensíveis.
- **Checkpoint** — ponto em que o fluxo salva estado e pausa até entrada externa.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão):* Por que Marina não deixa o modelo chamar `reembolsar` direto?

   *Resposta:* Reembolso é irreversível e sensível; HITL garante revisão antes do ERP e permite rejeitar sem efeito colateral, como no log que só executa após `human:approve`.

2. *Pergunta (regulação):* O que o Artigo 14 da EU AI Act exige sobre supervisão?

   *Resposta:* Sistemas de alto risco devem ser projetados para supervisão efetiva por pessoas durante o uso, incluindo decidir não usar ou ignorar a saída. [[3]](https://artificialintelligenceact.eu/article/14/) [[4]](https://artificialintelligenceact.eu/article/14/)

3. *Pergunta (mecanismo):* O que o log do exemplo mostra sobre a retomada após aprovação?

   *Resposta:* Após `checkpoint:aguardando`, a linha `human:approve` precede a execução do reembolso; se a decisão fosse `reject`, `executed` ficaria falso e nenhum pagamento seria enviado.

## Referências

1. Anthropic. *Agents — human feedback checkpoints*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
2. Anthropic. *Stopping conditions*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
3. European Union. *Article 14 — Human Oversight (1)*. https://artificialintelligenceact.eu/article/14/ (acesso em 2026-12-14).
4. European Union. *Article 14 — paragraph 4(d)*. https://artificialintelligenceact.eu/article/14/ (acesso em 2026-12-14).
5. Model Context Protocol. *Tools — human in the loop*. https://modelcontextprotocol.io/specification/2026-07-28/server/tools (acesso em 2026-12-14).