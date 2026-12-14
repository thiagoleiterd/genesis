---
status: verificado
etapas_criticas:
  [mensagem do usuário, montagem do contexto, inferência do modelo, execução das tools, histórico cresce, limite de turnos, resposta final]
resumo_modulo: 'O harness é o runtime ao redor do modelo: contexto (instruções, tools, histórico), laço de inferência e execução, limites e camadas que os outros cards do módulo detalham.'
revisar_em: 2027-06-14
---

# Anatomia do harness

## Definição

**Harness** (nesse módulo) é o conjunto de código e políticas que envolve o modelo num [agente](../../03-agentes/agentes/README.md) e faz o sistema funcionar de ponta a ponta: monta o contexto (instruções de sistema, definições de [tools](../../03-agentes/tool-use/README.md) e histórico), roda o [laço do agente](../../03-agentes/agentes/README.md) (inferir → executar tools → devolver resultados), aplica limites e expõe ganchos para memória, ambiente isolado e verificação. [[1]](https://www.anthropic.com/research/building-effective-agents) O modelo sozinho só gera texto; o harness é quem transforma essa saída em ações no mundo e em resposta final ao usuário. [[2]](https://code.claude.com/docs/en/agent-sdk/agent-loop) SDKs de agente tratam esse pacote como **runtime gerenciado** — instruções, laço embutido, sessões e tracing — em contraste com chamar a API do modelo direto e implementar tudo no seu código. [[3]](https://openai.github.io/openai-agents-python/)

## Exemplo Real

Pedro mantém um assistente de pedidos (cenário ilustrativo). O modelo já sabe consultar status, mas em produção o que importa é o *runtime*: sem montar contexto e sem laço, não há agente, só um chat. Pedro reproduziu um harness mínimo em `.cache/examples/anatomia-do-harness.py` — sem API, com um plano fixo no lugar do modelo — e executou em 2026-12-14 com `make example F=.cache/examples/anatomia-do-harness.py` (Python 3.11.15, biblioteca padrão, 256 MB, 1 CPU, 60 s, sem rede):

```json
{"harness_layers": ["system_prompt", "tool_registry", "agent_loop", "max_turns", "history_growth"], "max_turns": 5, "turns_used": 3, "tool_executions": 2, "duplicate_tool_calls": 1, "stop_reason": "model_finished", "history_chars": 368, "estimated_context_tokens": 53, "final_text": "O pedido 6120 está atrasado; estamos priorizando a entrega.", "message_count": 5}
```

O plano simulado chamou `consultar_pedido` duas vezes iguais antes de responder — um desperdício que o harness registrou (`duplicate_tool_calls`: 1) e que, com histórico real, inflaria a [janela de contexto](../../01-fundamentos/janela-de-contexto/README.md). Pedro pergunta: quais peças desse runtime são obrigatórias antes de ligar um modelo de verdade, e onde colocar limites para não repetir o mesmo erro em silêncio?

## Como Funciona na Prática

Pedro separa o harness em camadas que reaparecem nos SDKs. Na **montagem do contexto**, cada turno envia ao modelo o prompt de sistema, as definições das tools e o histórico acumulado — exatamente o pacote descrito no loop do Agent SDK da Anthropic. [[4]](https://code.claude.com/docs/en/agent-sdk/agent-loop) Isso espelha o LLM aumentado da Anthropic: o mesmo modelo, enriquecido com recuperação, tools e memória quando o caso pede. [[5]](https://www.anthropic.com/research/building-effective-agents)

Na inferência do modelo, a saída pode ser texto, pedidos de tool ou ambos; o harness não confunde as duas coisas com a resposta entregue ao usuário. No laço oficial, o SDK executa cada tool pedida, coleta resultados e só então repete a inferência até não haver mais tool calls. [[2]](https://code.claude.com/docs/en/agent-sdk/agent-loop) A definição prática de agente na Anthropic é essa: LLM usando tools com feedback do ambiente a cada passo, não um único prompt monolítico. [[1]](https://www.anthropic.com/research/building-effective-agents)

Na execução das tools, o código do host (não o modelo) chama funções registradas — no OpenAI Agents SDK, isso faz parte do **laço embutido** que segue até a tarefa terminar. [[6]](https://openai.github.io/openai-agents-python/) Antes de executar, o harness pode usar **hooks** para interceptar, alterar ou bloquear chamadas, o que liga este card ao de verificação e permissões mais adiante. [[7]](https://code.claude.com/docs/en/agent-sdk/agent-loop)

Enquanto o laço roda, o histórico cresce: cada resultado de tool volta como mensagem e aumenta o que entra na próxima inferência — no experimento, `history_chars` foi a 368 com cinco mensagens. Esse crescimento é o motivo de tratar memória e compactação em outro card; aqui basta ver que o harness carrega o estado da conversa, não só o último turno.

Os limites de turnos fecham o circuito de segurança. No Agent SDK, `max_turns` conta cada turno com tools *mais* um turno final só com texto; sem esse turno extra, a sessão pode terminar com erro de limite e sem resposta final. [[8]](https://code.claude.com/docs/en/agent-sdk/agent-loop) A Anthropic recomenda condições de parada explícitas, como número máximo de iterações, para manter controle quando o modelo opera por muitas voltas. [[9]](https://www.anthropic.com/research/building-effective-agents) Pedro fixou `max_turns` em 5 no mock; o plano consumiu 3 turnos e parou com `model_finished`.

Por fim, a resposta final é o texto sem novas tool calls — no JSON, a frase sobre o pedido 6120. SDKs também expõem camadas que este módulo aprofunda nos cards seguintes: Sessions como memória de trabalho entre turnos no Agents SDK [[10]](https://openai.github.io/openai-agents-python/), guardrails e handoffs no mesmo runtime [[3]](https://openai.github.io/openai-agents-python/), e spans OpenTelemetry como `execute tool` para instrumentar plano, invocação e execução no framework. [[11]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md) [[12]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md)

O script é deliberadamente simples: modelo simulado, uma tool, contagem grosseira de tokens e sem rede. Em produção, Pedro plugaria um provedor real, registro de tools tipado, observabilidade e as políticas dos cards de sandbox, memória e hooks.

## Diagrama

![Anatomia do harness: mensagem passa por contexto, inferência, tools e histórico até limite de turnos ou resposta final; riscos em hooks e estouro](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Mensagem do usuário:* inicia o laço com o pedido ao assistente.
- *Montagem do contexto:* sistema, tools e histórico enviados ao modelo.
- *Inferência do modelo:* decide entre texto final ou tool calls.
- *Execução das tools:* host roda as funções e devolve resultados.
- *Histórico cresce:* cada tool infla o contexto do próximo turno.
- *Limite de turnos:* freio antes de loop infinito; pode cortar sem resposta.
- *Resposta final:* texto sem novas tools, entregue ao usuário.

## Trade-offs e Armadilhas Comuns

- Chamar só a API do modelo e chamar isso de “agente” ignora metade do harness: sem laço e execução de tools, não há feedback do ambiente. [[1]](https://www.anthropic.com/research/building-effective-agents)
- Laço sem `max_turns` (ou equivalente) deixa tarefas abertas rodando até estourar custo; o Agent SDK permite rodar sem limite até o modelo parar sozinho — útil em protótipo, arriscado em produção. [[13]](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Confundir turno com chamada HTTP única: um turno pode incluir várias tools; o contador de turnos segue outra regra. [[8]](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Duplicar a mesma tool call no laço, como no mock (`duplicate_tool_calls`: 1), gasta contexto e tempo sem novo fato; o harness deveria deduplicar ou o prompt exigir consulta única.
- Empilhar framework antes de entender o laço dificulta debug; a Anthropic sugere começar com APIs diretas e só subir abstração quando medir ganho. [[1]](https://www.anthropic.com/research/building-effective-agents)
- Números do JSON são do mock em 2026-12-14 e podem mudar com modelo, tools e histórico reais.

## Termos Novos

- **Harness** — runtime ao redor do modelo que monta contexto, executa o laço agente–tools–ambiente e aplica limites e políticas.
- **Montagem do contexto** — etapa em que o host junta instruções de sistema, definições de tools e histórico antes de cada inferência.
- **Runtime gerenciado** — pacote de laço, tools, limites, sessões e tracing oferecido por um SDK em vez de implementação manual sobre a API do modelo.
- **Laço embutido** — implementação do laço do agente dentro de um SDK ou framework, em oposição a um laço escrito à mão na aplicação.
- **Hooks** — pontos no harness onde código do host intercepta ou altera tool calls (e outros eventos) antes ou depois da execução.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Pedro pode chamar só a API do modelo e ignorar o harness gerenciado do SDK. Quando o runtime gerenciado compensa?

   *Resposta:* Compensa quando você quer que o runtime cuide de turnos, execução de tools, guardrails, handoffs ou sessões, em vez de implementar o laço à mão. [[3]](https://openai.github.io/openai-agents-python/) Chamar só o modelo cobre geração de texto, não o feedback do ambiente que define um agente. [[1]](https://www.anthropic.com/research/building-effective-agents)

2. *Pergunta (falha ou armadilha):* O mock registrou `duplicate_tool_calls`: 1 com duas consultas iguais ao pedido 6120. Por que isso é problema no harness real?

   *Resposta:* Cada resultado volta ao histórico e infla o contexto da próxima inferência; repetir a mesma tool sem fato novo gasta janela e latência sem melhorar a resposta. O doc cita `history_chars` 368 no experimento e liga o efeito à janela de contexto.

3. *Pergunta (número ou caso novo):* Com `max_turns` 5 no script, quantos turnos foram usados e qual foi o `stop_reason`?

   *Resposta:* `turns_used` é 3 e `stop_reason` é `model_finished`, porque o plano terminou com texto final antes do teto. O Agent SDK conta ainda um turno final só com texto no limite oficial. [[8]](https://code.claude.com/docs/en/agent-sdk/agent-loop)

## Referências

1. Anthropic. *Building effective agents — Agents*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
2. Anthropic. *How the agent loop works — Execute tools*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
3. OpenAI. *Agents SDK — runtime manages turns*. https://openai.github.io/openai-agents-python/ (acesso em 2026-12-14).
4. Anthropic. *How the agent loop works — Receive prompt*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
5. Anthropic. *Building effective agents — augmented LLM*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
6. OpenAI. *Agents SDK — built-in loop*. https://openai.github.io/openai-agents-python/ (acesso em 2026-12-14).
7. Anthropic. *How the agent loop works — hooks*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
8. Anthropic. *How the agent loop works — Count each turn*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
9. Anthropic. *Building effective agents — stopping conditions*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
10. OpenAI. *Agents SDK — Sessions*. https://openai.github.io/openai-agents-python/ (acesso em 2026-12-14).
11. OpenTelemetry. *GenAI agent spans — Execute tool*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md (acesso em 2026-12-14).
12. OpenTelemetry. *GenAI agent spans — plan and execute*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md (acesso em 2026-12-14).
13. Anthropic. *How the agent loop works — max_turns*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).