---
status: verificado
etapas_criticas: [requisição do cliente, balde de tokens, limite excedido, resposta 429, espera retry-after, requisição aceita]
resumo_modulo: 'Limites de RPM e tokens (token bucket) no provedor e no app; 429 com retry-after vs spend cap sem header — alinhado ao card de retries.'
revisar_em: 2027-06-14
---

# Rate limits

## Definição

**Rate limit** (limite de taxa) é o teto de requisições ou tokens que um provedor ou sua aplicação aceita num intervalo. Quando o cliente passa desse teto, a API responde HTTP 429 — semântica padrão de “muitas requisições num período”. [[7]](https://www.rfc-editor.org/rfc/rfc6585#section-4) A Anthropic mede mensagens em **RPM** (*requests per minute*), **ITPM** (*input tokens per minute*) e OTPM e usa o algoritmo **Token bucket**, em que a capacidade se reabastece continuamente até o máximo do tier. [[1]](https://platform.claude.com/docs/en/api/rate-limits) [[2]](https://platform.claude.com/docs/en/api/rate-limits) Respostas 429 podem trazer cabeçalho **Retry-After**; já 429 de spend cap mensal não traz esse cabeçalho e retries imediatos continuam falhando. [[5]](https://platform.claude.com/docs/en/api/rate-limits) *(Limites numéricos por tier são específicos da Anthropic; o 429 e Retry-After vêm do padrão HTTP.)*

## Exemplo Real

Paulo adiciona limite por usuário antes de bater no tier da Anthropic (cenário ilustrativo). O script `.cache/examples/rate-limits.py` (stdlib, `make example`, 256 MB, 1 CPU, sem rede, 2026-12-14) modela um **token bucket** com capacidade 5, reabastecimento 2 tokens/s e 12 requisições em rajada a cada 50 ms:

```json
{"capacity": 5.0, "refill_per_sec": 2.0, "allowed": 6, "rejected": 6, "events": [{"req": 6, "status": 429, "retry_after_s": 0.25}]}
```

Seis chamadas passam, seis recebem 429 com `retry_after_s` calculado. Paulo liga isso ao [retry com backoff](../retries-e-fallbacks/README.md): respeitar `Retry-After` evita amplificar o problema. [[4]](https://platform.claude.com/docs/en/api/rate-limits) [[8]](https://www.rfc-editor.org/rfc/rfc6585#section-4)

## Como Funciona na Prática

Rajadas curtas podem estourar RPM mesmo com média abaixo do limite — a documentação da Anthropic avisa que 60 RPM pode valer ~1 requisição por segundo efetivo. [[3]](https://platform.claude.com/docs/en/api/rate-limits) Paulo coloca um bucket na borda (Cloudflare AI Gateway oferece rate limiting de entrada) [[6]](https://developers.cloudflare.com/ai-gateway/) e outro por `user_id` na API para um cliente não consumir a cota de todos.

Quando o bucket local rejeita, ele devolve 429 com tempo de espera — espelhando `Retry-After` do RFC. [[8]](https://www.rfc-editor.org/rfc/rfc6585#section-4) Quando o 429 vem do spend cap, o código distingue pela ausência de `retry-after` e troca a estratégia: fila, mensagem ao usuário ou revisão de tier — não retry em loop. [[5]](https://platform.claude.com/docs/en/api/rate-limits)

## Diagrama

![Rate limits: balde de tokens aceita ou nega; 429 com Retry-After ou spend cap sem header](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Requisição do cliente:* consome crédito do bucket local ou segue ao provedor.
- *Balde de tokens:* decide com base na capacidade reabastecida.
- *Limite excedido:* rajada sem tokens disponíveis.
- *Resposta 429:* rejeição com ou sem `Retry-After`.
- *Espera retry-after:* pausa antes de reenviar.
- *Requisição aceita:* passa quando há capacidade.

## Trade-offs e Armadilhas Comuns

- Retry agressivo em 429 sincroniza todos os clientes; combine com backoff do card anterior.
- Spend cap 429 parece rate limit mas não se resolve com espera curta. [[5]](https://platform.claude.com/docs/en/api/rate-limits)
- Limitar só RPM ignora ITPM em prompts gigantes. [[2]](https://platform.claude.com/docs/en/api/rate-limits)
- Bucket sem persistência reinicia a cada instância — em produção use store compartilhado.
- Valores 5/2/12 do exemplo são didáticos (2026-12-14); tiers reais mudam na console Anthropic.

## Termos Novos

- **Rate limit** — teto de uso (requisições ou tokens) num período, aplicado por provedor ou aplicação.
- **Token bucket** — algoritmo em que créditos de capacidade se reabastecem continuamente até um máximo (não confundir com tokens de LLM).
- **RPM** — limite de requisições por minuto na API Anthropic.
- **ITPM** — limite de tokens de entrada por minuto na API Anthropic.
- **Retry-After** — cabeçalho HTTP que indica quantos segundos esperar antes de nova tentativa.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Paulo deve tratar todo 429 com a mesma espera do bucket local?

   *Resposta:* Não. 429 de rate limit real pode trazer `Retry-After`; spend cap mensal não traz o cabeçalho e retries imediatos falham até o mês virar. [[5]](https://platform.claude.com/docs/en/api/rate-limits) O bucket local calcula espera própria só para o limite por usuário.

2. *Pergunta (falha ou armadilha):* Por que 12 requisições em 50 ms geram mais 429 do que a capacidade 5 sugere?

   *Resposta:* Tokens reabastecem a 2/s, então após esgotar os 5 iniciais algumas requisições passam quando créditos voltam — o script registra 6 aceitas e 6 rejeitadas, mostrando refill contínuo do token bucket. [[1]](https://platform.claude.com/docs/en/api/rate-limits)

3. *Pergunta (número ou caso novo):* No exemplo, quantas requisições foram aceitas e qual `retry_after_s` aparece na requisição 6?

   *Resposta:* Seis aceitas. Na requisição 6 o status é 429 com `retry_after_s` 0,25 no JSON do script.

## Referências

1. Anthropic. *Token bucket algorithm*. https://platform.claude.com/docs/en/api/rate-limits (acesso em 2026-12-14).
2. Anthropic. *RPM, ITPM, OTPM*. https://platform.claude.com/docs/en/api/rate-limits (acesso em 2026-12-14).
3. Anthropic. *429 when exceeding limits*. https://platform.claude.com/docs/en/api/rate-limits (acesso em 2026-12-14).
4. Anthropic. *retry-after on rate limit*. https://platform.claude.com/docs/en/api/rate-limits (acesso em 2026-12-14).
5. Anthropic. *Spend cap without retry-after*. https://platform.claude.com/docs/en/api/rate-limits (acesso em 2026-12-14).
6. Cloudflare. *AI Gateway rate limiting*. https://developers.cloudflare.com/ai-gateway/ (acesso em 2026-12-14).
7. IETF. *RFC 6585 — 429 definition*. https://www.rfc-editor.org/rfc/rfc6585#section-4 (acesso em 2026-12-14).
8. IETF. *RFC 6585 — Retry-After*. https://www.rfc-editor.org/rfc/rfc6585#section-4 (acesso em 2026-12-14).