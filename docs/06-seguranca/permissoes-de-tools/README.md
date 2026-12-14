---
status: verificado
etapas_criticas: [tool call do modelo, registro de tools, escopos exigidos, token OAuth, autorização no código, execução ou bloqueio, registro de auditoria]
resumo_modulo: "Cada tool do agente deve exigir escopos OAuth mínimos no token do usuário; o código autoriza antes de executar, não o modelo. Liga MCP, tool use e barreira de privilégio com step-up e resposta insufficient_scope."
revisar_em: 2027-06-14
---

# Permissões de tools

## Definição

**Permissões de tools** (no sentido de autorização de ferramentas) é a disciplina de amarrar cada [tool](../../03-agentes/tool-use/README.md) a **escopos OAuth** (strings que descrevem o que um token pode fazer) e recusar execução quando o token do usuário não cobre a operação — independentemente do que o modelo pediu. [[4]](https://oauth.net/2/) No [MCP](../../03-agentes/mcp/README.md) com transporte HTTP, o cliente age como cliente OAuth 2.1 e o servidor MCP como recurso protegido; servidores devem indicar escopos necessários e clientes devem pedir só o mínimo para a operação. [[1]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) [[2]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) [[3]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) Isso materializa o privilégio mínimo recomendado pela OWASP para aplicações com LLM: limitar o que o sistema pode fazer no código, não confiar no modelo. [[5]](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)

## Exemplo Real

Marina conectou um servidor MCP de pedidos ao assistente. O modelo pode chamar `consultar_pedido`, `cancelar_pedido` ou `enviar_email`, mas o token do cliente no chat de suporte nasce só com `orders:read` após login OAuth — cenário ilustrativo alinhado ao MCP, onde o desafio `WWW-Authenticate` pode listar `scope="files:read"` para guiar pedidos mínimos. [[2]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)

O script `.cache/examples/permissoes-de-tools.py` rodou em 2026-12-14 com `make example F=.cache/examples/permissoes-de-tools.py` (Python 3.11.15, biblioteca padrão, 256 MB, 1 CPU, 60 s, sem rede):

```json
{"token_scopes_default": ["orders:read"], "attempts": [{"tool": "consultar_pedido", "scopes": ["orders:read"], "allowed": true, "required": ["orders:read"], "missing": []}, {"tool": "cancelar_pedido", "scopes": ["orders:read"], "allowed": false, "required": ["orders:write"], "missing": ["orders:write"]}, {"tool": "cancelar_pedido", "scopes": ["orders:read", "orders:write"], "allowed": true, "required": ["orders:write"], "missing": []}, {"tool": "enviar_email", "scopes": ["orders:read"], "allowed": false, "required": ["mail:send"], "missing": ["mail:send"]}], "blocked_without_consent": 2}
```

Consultar com leitura passa; cancelar ou e-mail falham até o usuário conceder escopos extras (`orders:write`), simulando step-up após consentimento. Em produção, o servidor MCP responderia `insufficient_scope` em tempo de execução. [[6]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)

## Como Funciona na Prática

Depois do [prompt injection](../prompt-injection/README.md), Marina assume que o modelo pode ser enganado a chamar qualquer tool listada. A **autorização no código** no host mapeia o nome da tool para escopos exigidos, compara com o **token OAuth** do usuário atual e só então executa ou bloqueia. [[5]](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) O OAuth 2.0 existe para essa delegação: o app age com permissões limitadas em nome do usuário, não com credencial ampla do operador. [[4]](https://oauth.net/2/)

No MCP HTTP, metadados do recurso e cabeçalhos 401 orientam quais escopos pedir na autorização, evitando que o cliente solicite permissões excessivas por padrão. [[2]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) [[3]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) Se o token já existe mas falta escopo para uma operação nova, o **step-up de escopo** pede consentimento adicional — alinhado à recomendação de aprovação humana para operações privilegiadas. [[7]](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)

Cada decisão deve gerar registro de auditoria: tool, escopos presentes, faltantes e resultado. Isso não substitui [guardrails](../guardrails/README.md), mas impede que uma tool call maliciosa use credencial além do que o usuário aprovou.

## Diagrama

![Permissões de tools: tool call passa por registro de escopos, compara token OAuth, autoriza no código e executa ou bloqueia com auditoria](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Tool call do modelo:* pedido estruturado após inferência.
- *Registro de tools:* tabela nome → escopos exigidos mantida pelo host.
- *Escopos exigidos:* conjunto mínimo para aquela operação.
- *Token OAuth:* permissões delegadas do usuário à sessão.
- *Autorização no código:* comparação determinística, não no prompt.
- *Execução ou bloqueio:* chama MCP/API ou retorna erro ao modelo.
- *Registro de auditoria:* evidência para segurança e suporte.

## Trade-offs e Armadilhas Comuns

- Dar ao assistente token de administrador “para funcionar sempre” anula o card inteiro; use tokens por sessão e escopos por tool.
- Listar dezenas de tools sem segregar credenciais amplia superfície — prefira servidores MCP com permissões separadas.
- Ignorar `insufficient_scope` e pedir que o modelo “tente de novo” sem step-up frustra o usuário e mantém o buraco.
- Confiar que o modelo escolhe tool certa: autorização no código deve validar mesmo quando o nome veio errado do modelo.
- Escopos e nomes de tools do mock são ilustrativos (valores sujeitos a mudança a partir de 2026-12-14).

## Termos Novos

- **Permissões de tools** — disciplina de vincular cada tool a escopos OAuth e bloquear execução quando o token do usuário não autoriza.
- **Escopos OAuth** — strings que definem quais operações um access token pode realizar em um recurso protegido.
- **Token OAuth** — credencial delegada obtida após consentimento do usuário, com tempo de vida e escopos limitados.
- **Autorização no código** — checagem determinística no host antes de executar uma tool, independente do pedido do modelo.
- **Step-up de escopo** — fluxo que pede permissões adicionais quando a operação exige escopos ausentes no token atual.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Por que Marina mantém `orders:read` no token padrão do chat em vez de incluir `mail:send`?

   *Resposta:* Para seguir privilégio mínimo: o token padrão cobre só consulta; enviar e-mail exige escopo `mail:send` que o experimento bloqueia quando ausente. O MCP recomenda pedir apenas escopos necessários à operação. [[3]](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) [[5]](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)

2. *Pergunta (falha ou armadilha):* O modelo emitiu `cancelar_pedido` após prompt injection. O que impede o cancelamento no cenário do script?

   *Resposta:* A autorização no código compara escopos: `cancelar_pedido` exige `orders:write`, ausente no token só com `orders:read`, resultando `allowed: false` e `missing: ["orders:write"]` até step-up.

3. *Pergunta (número ou caso novo):* Quantas tentativas do JSON foram bloqueadas sem consentimento extra além da consulta legítima?

   *Resposta:* `blocked_without_consent` é 2 — `cancelar_pedido` e `enviar_email` com token só de leitura; a consulta permanece permitida.

## Referências

1. Model Context Protocol. *Authorization — roles*. https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization (acesso em 2026-12-14).
2. Model Context Protocol. *Authorization — least privilege scopes*. https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization (acesso em 2026-12-14).
3. Model Context Protocol. *Authorization — scope selection*. https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization (acesso em 2026-12-14).
4. oauth.net. *OAuth 2.0*. https://oauth.net/2/ (acesso em 2026-12-14).
5. OWASP Gen AI Security Project. *LLM01 — privilege control*. https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (acesso em 2026-12-14).
6. Model Context Protocol. *Authorization — insufficient_scope*. https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization (acesso em 2026-12-14).
7. OWASP Gen AI Security Project. *LLM01 — human approval*. https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (acesso em 2026-12-14).