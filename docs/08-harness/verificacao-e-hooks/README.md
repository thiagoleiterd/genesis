---
status: verificado
etapas_criticas:
  [evento do harness, hook dispara, checagem determinística, bloqueio ou passagem, resultado ao modelo, registro para evals]
resumo_modulo: 'Hooks no host verificam ou bloqueiam tools e edições; saídas boas ou ruins alimentam golden set e CI.'
revisar_em: 2027-06-14
---

# Verificação e hooks

## Definição

**Verificação e hooks** são os pontos do [harness](../anatomia-do-harness/README.md) onde código determinístico observa ou interrompe o laço antes que um erro chegue ao usuário: os hooks do [harness](../anatomia-do-harness/README.md) rodam no processo do host, fora da janela do modelo, e podem validar entradas de tools ou negar comandos perigosos. [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop) Quando um hook rejeita uma tool call, ela não executa e o modelo recebe a mensagem de rejeição. [[2]](https://code.claude.com/docs/en/agent-sdk/agent-loop) A verificação contínua liga o harness ao [golden set](../../04-evals/golden-set/README.md) e ao CI de evals para capturar regressão cedo. [[4]](https://www.promptfoo.dev/docs/integrations/ci-cd/)

## Exemplo Real

No próprio Genesis, o hook `guard-generated.py` nega edição de arquivos gerados por `make build` (cenário real do repositório). Para ensinar o padrão de pós-tool, Nina simulou um hook `after_tool` em `.cache/examples/verificacao-e-hooks.py` (2026-12-14, `make example`, Python 3.11.15, stdlib, 256 MB, 1 CPU, sem rede):

```json
{"good": {"hook": {"ok": true, "result": {"pedido_id": "6120", "status": "atrasado"}}, "hooks_ran": ["after:consultar_pedido"]}, "bad": {"hook": {"ok": false, "error": "campo pedido_id ausente", "blocked_delivery_to_model": true}, "hooks_ran": ["after:consultar_pedido", "after:consultar_pedido"]}}
```

No caso `bad`, o hook bloqueou entregar JSON sem `pedido_id` ao modelo (`blocked_delivery_to_model`: true). Nina pergunta: como combinar hooks síncronos com evals no CI?

## Como Funciona na Prática

Cada evento do harness (tool pedida, tool concluída, compactação iminente) pode disparar um hook. `PreToolUse` é o mais usado para validar argumentos e bloquear comandos perigosos antes da execução. [[1]](https://code.claude.com/docs/en/agent-sdk/agent-loop) Por rodarem fora do contexto do LLM, hooks não consomem tokens da conversa — são checagens baratas. [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop)

Na **checagem determinística**, regras fixas (schema JSON, allowlist, lint) substituem julgamento do modelo. Se falhar, o host bloqueia ou deixa passar: devolve erro estruturado ao modelo ou segue o fluxo. No mock pós-tool, ausência de `pedido_id` ativa bloqueio.

O resultado entregue ao modelo só inclui dados que passaram no gate — evitando que o agente planeje em cima de tool output inválido.

Traces com span `execute tool` ajudam a auditar o que rodou e alimentam evals. [[6]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md) Falhas recorrentes viram casos no golden set; o CI roda evals para pegar regressão antes do deploy e pode falhar o build se limiares não forem atingidos. [[4]](https://www.promptfoo.dev/docs/integrations/ci-cd/) [[5]](https://www.promptfoo.dev/docs/integrations/ci-cd/)

O script é um hook educativo; produção combina PreToolUse, lint pós-edição (como no Genesis), observabilidade e [evals no CI](../../04-evals/evals-no-ci/README.md).

## Diagrama

![Verificação e hooks: evento aciona checagem, bloqueio ou entrega, registro para evals](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Evento do harness:* tool pedida ou concluída.
- *Hook dispara:* callback no host.
- *Checagem determinística:* schema, lint ou allowlist.
- *Bloqueio ou passagem:* segue ou retorna erro.
- *Resultado ao modelo:* só dados validados.
- *Registro para evals:* trace e casos no golden set.

## Trade-offs e Armadilhas Comuns

- Hook pesado no caminho crítico aumenta latência — mantenha validações O(1) ou assíncronas fora do turno.
- Só hook sem golden set não mede qualidade semântica da resposta final.
- Bloquear sem mensagem clara ao modelo gera loop de retry — devolva erro estruturado.
- Confundir hook com guardrail de modelo: hooks são código determinístico no host.
- Depender só de eval manual: CI com quality gate falha build quando métricas caem. [[5]](https://www.promptfoo.dev/docs/integrations/ci-cd/)
- JSON do exemplo é fictício (2026-12-14).

## Termos Novos

- **Verificação e hooks** — camada do harness que inspeciona ou interrompe o laço com código determinístico fora do modelo.
- **Checagem determinística** — validação por regras fixas (schema, lint, allowlist) em vez de inferência do LLM.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Nina deve validar tool output só com LLM-as-judge ou com hook?

   *Resposta:* Hook determinístico primeiro (barato e fora da janela); evals no CI pegam regressão de qualidade depois. [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop) [[4]](https://www.promptfoo.dev/docs/integrations/ci-cd/)

2. *Pergunta (falha ou armadilha):* O que o caso `bad` impediu ao setar `blocked_delivery_to_model`?

   *Resposta:* Impediu entregar ao modelo o JSON da tool sem campo `pedido_id`; o hook retornou `ok: false` e erro `campo pedido_id ausente`.

3. *Pergunta (número ou caso novo):* Quantas vezes `after:consultar_pedido` aparece em `hooks_ran` somando good e bad?

   *Resposta:* Três entradas no total — uma no `good` e duas no `bad` (duas chamadas à função no script).

## Referências

1. Anthropic. *Agent loop — PreToolUse*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
2. Anthropic. *Agent loop — hook rejection*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
3. Anthropic. *Agent loop — hooks sem contexto*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
4. Promptfoo. *CI/CD — Catch regressions early*. https://www.promptfoo.dev/docs/integrations/ci-cd/ (acesso em 2026-12-14).
5. Promptfoo. *CI/CD — Quality gates*. https://www.promptfoo.dev/docs/integrations/ci-cd/ (acesso em 2026-12-14).
6. OpenTelemetry. *Execute tool span*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md (acesso em 2026-12-14).