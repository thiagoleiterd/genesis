---
status: verificado
etapas_criticas:
  [turno do agente, estado fora do modelo, leitura do estado, resumo de histórico, inferência com memória, expiração]
resumo_modulo: 'Memória do harness fica fora do modelo (KV, sessões, arquivo): histórico entre turnos, compactação da janela e TTL por sessão.'
revisar_em: 2027-06-14
---

# Memória e estado

## Definição

**Memória e estado** no harness é tudo o que o [agente](../../03-agentes/agentes/README.md) precisa lembrar entre turnos ou sessões sem depender do peso interno do modelo: histórico de conversa, fatos de negócio e marcadores de progresso ficam em **estado fora do modelo** (arquivo, banco embarcado ou **KV store** em memória no host). [[1]](https://openai.github.io/openai-agents-python/sessions/) O desafio é equilibrar recall com a [janela de contexto](../../01-fundamentos/janela-de-contexto/README.md) — por isso entram **resumo de histórico** (compactação automática no SDK) e expiração de chaves. [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop)

## Exemplo Real

Luiza atende pedidos em chat (cenário ilustrativo). Cada sessão precisa lembrar o último `pedido_id` consultado, mas sessões diferentes não podem vazar dados. O script `.cache/examples/memoria-e-estado.py` simulou um KV com prefixo por sessão e TTL de 1 s na sessão B; rodou em 2026-12-14 com `make example` (Python 3.11.15, stdlib, 256 MB, 1 CPU, sem rede):

```json
{"session_a_hit": {"pedido_id": "6120"}, "session_b_expired": null, "keys_active": 1}
```

A sessão A ainda lê `6120`; a B expirou (`session_b_expired`: null) e só restou uma chave ativa. Luiza pergunta: onde persistir histórico longo sem estourar tokens na próxima inferência?

## Como Funciona na Prática

A cada turno do agente, o harness decide o que reidratar no prompt. No OpenAI Agents SDK, Sessions guardam histórico automaticamente entre runs da mesma sessão, dispensando remontar `.to_input_list()` manualmente a cada volta. [[1]](https://openai.github.io/openai-agents-python/sessions/) [[2]](https://openai.github.io/openai-agents-python/sessions/) Em produção isso costuma virar SQLiteSession ou outro backend embarcado — banco SQL local em arquivo, sem processo servidor dedicado. [[7]](https://www.sqlite.org/about.html)

O **estado fora do modelo** inclui também fatos curtos (como `ultimo_pedido`) em chaves prefixadas com o id da sessão, como no mock: `ses_100:ultimo_pedido` versus `ses_200:ultimo_pedido`. Na leitura, o host consulta o **KV store** antes de montar o contexto; chaves expiradas somem (`session_b_expired`).

Quando o histórico textual cresce demais, entra o **resumo de histórico**: o Agent SDK da Anthropic pode resumir mensagens antigas, liberar espaço e emitir `compact_boundary` no stream. [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop) Instruções que precisam sobreviver ao resumo devem morar em arquivos de projeto re-injetados (por exemplo regras em disco), não só na primeira mensagem do usuário. [[4]](https://code.claude.com/docs/en/agent-sdk/agent-loop) Hooks `PreCompact` permitem arquivar o transcript completo antes de resumir. [[5]](https://code.claude.com/docs/en/agent-sdk/agent-loop)

Depois da curadoria, a inferência recebe histórico (talvez resumido) mais fatos do KV. Expiração (`ttl` no exemplo) evita reter PII indefinidamente — em produção, política de retenção e criptografia entram aqui.

O experimento é KV em RAM; produção usaria Sessions persistentes, criptografia e auditoria. Agentes autônomos pedem testes extensivos inclusive de memória em ambientes isolados antes de produção. [[6]](https://www.anthropic.com/research/building-effective-agents)

## Diagrama

![Memória e estado: turno grava e lê KV, resume histórico se preciso, inferência e TTL](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Turno do agente:* dispara leitura e escrita de estado.
- *Estado fora do modelo:* KV, sessão ou arquivo.
- *Leitura do estado:* prefixo por sessão antes do prompt.
- *Resumo de histórico:* compactação quando a janela aperta.
- *Inferência com memória:* contexto curado vai ao modelo.
- *Expiração:* TTL remove chaves antigas.

## Trade-offs e Armadilhas Comuns

- Colar todo o histórico bruto na janela ignora resumo automático e custa tokens — mova fatos para KV estruturado. [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Estado global sem prefixo de sessão vaza contexto entre clientes (o mock evita isso com `ses_*`).
- TTL zero ou ausente retém dados sensíveis; alinhe expiração à política de privacidade.
- Confiar que o modelo “lembra” números críticos sem persistência: reproduza o experimento da sessão B expirada.
- Misturar `conversation_id` server-side com Sessions client-side no mesmo run do OpenAI SDK gera conflito — escolha um mecanismo. [[2]](https://openai.github.io/openai-agents-python/sessions/)
- Números do JSON são do mock em 2026-12-14.

## Termos Novos

- **Memória e estado** — dados que o harness persiste fora do modelo para continuidade entre turnos ou sessões.
- **Estado fora do modelo** — histórico, fatos e marcadores guardados em store do host, não nos pesos do LLM.
- **KV store** — armazenamento chave-valor no host onde o harness grava e lê memória de curto prazo.
- **Resumo de histórico** — substituição ou síntese de mensagens antigas para caber na janela de contexto.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Luiza deve colar todo o histórico de chat em cada turno ou usar resumo + KV?

   *Resposta:* Resumo + KV: colar tudo ignora resumo automático e custa tokens; fatos como `ultimo_pedido` ficam no store com prefixo de sessão, e o SDK pode resumir mensagens antigas. [[3]](https://code.claude.com/docs/en/agent-sdk/agent-loop)

2. *Pergunta (falha ou armadilha):* Por que `session_b_expired` voltou null no script?

   *Resposta:* A sessão B usou TTL de 1 segundo e o script esperou 1,1 s antes da leitura, então a chave expirou e foi removida do store, enquanto a sessão A sem TTL curto ainda retorna `pedido_id` 6120.

3. *Pergunta (número ou caso novo):* Quantas chaves ativas sobraram no KV após o experimento?

   *Resposta:* `keys_active` é 1 — só a chave da sessão A permanece após a expiração da sessão B.

## Referências

1. OpenAI. *Sessions — maintains history*. https://openai.github.io/openai-agents-python/sessions/ (acesso em 2026-12-14).
2. OpenAI. *Sessions — without manual to_input_list*. https://openai.github.io/openai-agents-python/sessions/ (acesso em 2026-12-14).
3. Anthropic. *Agent loop — summarizing older history*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
4. Anthropic. *Agent loop — rules in CLAUDE.md*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
5. Anthropic. *Agent loop — PreCompact hook*. https://code.claude.com/docs/en/agent-sdk/agent-loop (acesso em 2026-12-14).
6. Anthropic. *Building effective agents — sandbox testing*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
7. SQLite. *About SQLite — serverless database*. https://www.sqlite.org/about.html (acesso em 2026-12-14).