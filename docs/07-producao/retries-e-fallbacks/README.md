---
status: verificado
etapas_criticas: [chamada ao provedor, erro temporário, decisão de retry, espera com backoff, fallback, resposta ao usuário]
resumo_modulo: 'Retry com backoff em falhas transitórias (429/529/5xx) e fallback para outro modelo ou provedor quando o primário esgota tentativas — sem repetir ações destrutivas.'
revisar_em: 2027-06-14
---

# Retries e fallbacks

## Definição

[Retry](../../03-agentes/workflows/README.md), aplicado aqui a chamadas HTTP ao provedor, é repetir uma requisição que falhou por motivo *transitório* — provedor sobrecarregado, timeout de rede ou limite momentâneo — depois de uma pausa. **Fallback** é trocar para outro modelo, região ou provedor quando o caminho principal não responde dentro da política de tentativas. A API da Anthropic documenta erros como `overloaded_error` (HTTP 529) e orienta o SDK a reenviar com backoff exponencial entre 0,5 s e 8 s, respeitando `retry-after` quando existir. [[1]](https://platform.claude.com/docs/en/api/errors) [[3]](https://platform.claude.com/docs/en/api/errors) Gateways como o Cloudflare AI Gateway centralizam retries e *model fallback* na borda. [[7]](https://developers.cloudflare.com/ai-gateway/) O padrão de **exponential backoff** com **jitter** (variação aleatória na espera) é recomendado em guias neutros de nuvem para não sincronizar rajadas de clientes. [[9]](https://cloud.google.com/storage/docs/retry-strategy) [[10]](https://cloud.google.com/storage/docs/retry-strategy) *(Comportamento de status e cabeçalhos específico da Anthropic; backoff/jitter aplicam-se de forma geral.)*

## Exemplo Real

Helena opera um assistente de reembolsos (cenário ilustrativo). Na terça-feira o provedor primário devolve 529 duas vezes seguidas e só na terceira tentativa responde 200. Ela modela isso em `.cache/examples/retries-e-fallbacks.py` (Python 3.11, stdlib, `make example`, 256 MB, 1 CPU, sem rede, 2026-12-14) com no máximo três tentativas e backoff [0,5, 1,0, 2,0] s (teto 8 s, como no SDK Claude). [[2]](https://platform.claude.com/docs/en/api/errors) [[3]](https://platform.claude.com/docs/en/api/errors)

Saída:

```json
{"primary": {"ok": true, "response": "Resposta do reembolso: até 5 dias úteis.", "attempts": 3, "log": [{"attempt": 1, "status": 529, "provider": "primary", "elapsed_ms": 0.01}, {"attempt": 2, "status": 529, "provider": "primary", "elapsed_ms": 0.04}, {"attempt": 3, "status": 200, "provider": "primary", "elapsed_ms": 0.06}]}, "fallback": null, "backoff_cap_seconds": 8.0, "backoff_sequence_s": [0.5, 1.0, 2.0]}
```

O fallback mock nem roda porque o primário vence na terceira rodada. Se o primário esgotasse as três tentativas, o código passaria para o provedor `fallback`. Helena pergunta: quando retry vira loop caro e quando fallback mascara bug de prompt?

## Como Funciona na Prática

Helena classifica erros antes de repetir qualquer coisa. A Anthropic distingue 529 `overloaded_error` de 400 de validação: só os status que o SDK lista — 408, 409, 429, 5xx e falhas de conexão — entram na fila de retry automático, salvo se `x-should-retry: false` vier explícito. [[5]](https://platform.claude.com/docs/en/api/errors) Para 429 `rate_limit_error`, ela checa se é teto de gasto: nesse caso a documentação avisa que novas tentativas imediatas continuam falhando até a janela abrir de novo. [[6]](https://platform.claude.com/docs/en/api/errors)

Na prática ela implementa três camadas: (1) respeitar `retry-after` [[4]](https://platform.claude.com/docs/en/api/errors); (2) aplicar exponential backoff com jitter para espalhar carga [[10]](https://cloud.google.com/storage/docs/retry-strategy); (3) após `max_attempts` (o SDK padrão usa três chamadas no total [[2]](https://platform.claude.com/docs/en/api/errors)), acionar **fallback** — no laboratório um segundo mock; em produção outro modelo via aliases do AI Gateway. [[8]](https://developers.cloudflare.com/ai-gateway/)

Retries só são seguros quando a operação é *idempotente* ou quando o cliente envia a mesma chave de deduplicação: reenviar “debitar conta” não entra na mesma política que reenviar “resumir ticket”. O mock só relê estado estático.

Com [observabilidade](../observabilidade/README.md) ela registra cada tentativa (status, provedor, tempo de espera) para ver se o fallback dispara mais do que deveria.

## Diagrama

![Retries: erro temporário leva a decisão; backoff reenvia; fallback ou 200 entregam resposta](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Chamada ao provedor:* primeira tentativa HTTP/SDK.
- *Erro temporário:* 429/529/5xx ou timeout.
- *Decisão de retry:* lê `x-should-retry` e política local.
- *Espera com backoff:* `retry-after` ou exponencial com jitter.
- *Fallback:* outro modelo após esgotar tentativas.
- *Resposta ao usuário:* sucesso do primário ou do fallback.

## Trade-offs e Armadilhas Comuns

- Retry infinito em 429 de spend cap amplia custo sem sucesso. [[6]](https://platform.claude.com/docs/en/api/errors)
- Fallback para modelo mais barato pode piorar qualidade; registre qual provedor atendeu cada usuário.
- Sem jitter, muitos clientes retomam juntos após o mesmo backoff (efeito manada). [[10]](https://cloud.google.com/storage/docs/retry-strategy)
- Repetir tool calls que escrevem dados exige idempotency key — fora do escopo do mock.
- Confiar só no retry do SDK sem observar `x-should-retry` ignora sinal do servidor. [[5]](https://platform.claude.com/docs/en/api/errors)
- Sequência [0,5, 1, 2] s e teto 8 s espelham a doc Anthropic em 2026-12-14; provedores podem mudar.

## Termos Novos

- **Fallback** — caminho alternativo (modelo, região ou provedor) quando o primário falha após a política de retries.
- **Exponential backoff** — espera que dobra a cada falha até um teto máximo.
- **Jitter** — aleatoriedade somada ao backoff para evitar que muitos clientes retentem no mesmo instante.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Helena deve configurar `max_retries` alto para todo 429?

   *Resposta:* Não indiscriminadamente. 429 de spend cap continua falhando até a janela abrir; a documentação pede limitar retries nesse caso. [[6]](https://platform.claude.com/docs/en/api/errors) Para 529 overload, retries com backoff fazem sentido dentro do teto do SDK.

2. *Pergunta (falha ou armadilha):* Por que o exemplo não aciona fallback?

   *Resposta:* O provedor primário mock falha duas vezes com 529 e retorna 200 na terceira tentativa dentro de `max_attempts` 3, então `fallback` fica `null` na saída JSON.

3. *Pergunta (número ou caso novo):* Qual sequência de backoff (segundos) o script imprime e quantas tentativas o SDK Claude usa por padrão?

   *Resposta:* O script imprime `[0.5, 1.0, 2.0]` com teto 8 s, alinhado à doc Anthropic. O SDK padrão faz até duas retries (três chamadas no total). [[2]](https://platform.claude.com/docs/en/api/errors) [[3]](https://platform.claude.com/docs/en/api/errors)

## Referências

1. Anthropic. *529 overloaded_error*. https://platform.claude.com/docs/en/api/errors (acesso em 2026-12-14).
2. Anthropic. *Retries — max attempts*. https://platform.claude.com/docs/en/api/errors (acesso em 2026-12-14).
3. Anthropic. *Retries — exponential backoff*. https://platform.claude.com/docs/en/api/errors (acesso em 2026-12-14).
4. Anthropic. *Retries — retry-after*. https://platform.claude.com/docs/en/api/errors (acesso em 2026-12-14).
5. Anthropic. *Retries — status retried*. https://platform.claude.com/docs/en/api/errors (acesso em 2026-12-14).
6. Anthropic. *429 spend cap*. https://platform.claude.com/docs/en/api/errors (acesso em 2026-12-14).
7. Cloudflare. *AI Gateway — retries and fallback*. https://developers.cloudflare.com/ai-gateway/ (acesso em 2026-12-14).
8. Cloudflare. *Routing — model aliases*. https://developers.cloudflare.com/ai-gateway/ (acesso em 2026-12-14).
9. Google Cloud. *Exponential backoff definition*. https://cloud.google.com/storage/docs/retry-strategy (acesso em 2026-12-14).
10. Google Cloud. *Backoff with jitter*. https://cloud.google.com/storage/docs/retry-strategy (acesso em 2026-12-14).