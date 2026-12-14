---
status: verificado
etapas_criticas: [pico de requisições, enfileiramento, worker consumidor, processamento limitado, trabalho concluído]
resumo_modulo: 'Desacoplar trabalho pesado da requisição HTTP com fila e workers no ritmo dos rate limits — absorve picos sem derrubar a API.'
revisar_em: 2027-06-14
---

# Filas e picos

## Definição

**Fila de mensagens** é um buffer entre quem produz trabalho (HTTP, webhook, upload) e quem executa tarefas lentas (indexar, transcrever, avaliar em lote). O produtor enfileira e responde rápido; cada **Worker consumidor** puxa mensagens no ritmo permitido pelos [rate limits](../rate-limits/README.md). Cloudflare Queues promete entrega garantida e permite batching, retries e atrasos na mensagem. [[1]](https://developers.cloudflare.com/queues/) [[2]](https://developers.cloudflare.com/queues/) Quando o consumo falha de forma persistente, **dead letter queue** (fila de mensagens mortas) redireciona o payload para análise. [[3]](https://developers.cloudflare.com/queues/)

## Exemplo Real

Ana indexa PDFs enviados por centenas de usuários na black friday (cenário ilustrativo). Em vez de indexar dentro do POST, ela enfileira. O mock `.cache/examples/filas-e-picos.py` (stdlib, `make example`, 2026-12-14) recebe 20 jobs num pico e um worker processa até 3 por tick:

```json
{"burst_enqueued": 20, "worker_max_per_tick": 3, "ticks_until_empty": 7, "processed_total": 20, "queue_depth_end": 0}
```

A API devolve 202 em produção; aqui o foco é a fila esvaziar em 7 ticks sem perder jobs. Ana pergunta: por que isso ajuda nos limites de RPM da Anthropic?

## Como Funciona na Prática

Picos curtos disparam 429 mesmo abaixo do tier médio — a Anthropic documenta rajadas que ultrapassam o bucket. [[4]](https://platform.claude.com/docs/en/api/rate-limits) A fila suaviza o gráfico: requisições viram mensagens; workers puxam conforme tokens disponíveis (capacidade reabastece no token bucket [[5]](https://platform.claude.com/docs/en/api/rate-limits)).

Ana combina fila + [retries com backoff](../retries-e-fallbacks/README.md) no consumidor: falha transitória reprocessa com espera crescente. [[6]](https://cloud.google.com/storage/docs/retry-strategy) Mensagens envenenadas vão para DLQ em vez de bloquear a fila principal. [[3]](https://developers.cloudflare.com/queues/)

Com [observabilidade](../observabilidade/README.md) ela mede profundidade da fila e tempo em fila — alerta quando o **Backlog** cresce mais rápido que o consumo.

## Diagrama

![Filas: pico enfileira, worker consome com limite de taxa, DLQ para falhas persistentes](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Pico de requisições:* muitos uploads simultâneos.
- *Enfileiramento:* API responde rápido e persiste jobs.
- *Worker consumidor:* tira mensagens da fila.
- *Processamento limitado:* respeita RPM/ITPM ou tamanho do lote.
- *Trabalho concluído:* indexação ou tarefa pesada finalizada.

## Trade-offs e Armadilhas Comuns

- Fila sem DLQ: um job ruim trava reprocessamento infinito.
- Processar na requisição durante pico repete 429 e timeout.
- Ordem global pode não ser necessária; particione por tenant.
- At-least-once exige idempotência no worker.
- 20 jobs e 3 por tick são didáticos; produção usa métricas reais de ITPM.

## Termos Novos

- **Fila de mensagens** — buffer assíncrono entre produtor e consumidor de tarefas.
- **Worker consumidor** — processo que tira mensagens da fila no ritmo configurado.
- **Dead letter queue** — destino para mensagens que falharam após retries.
- **Backlog** — mensagens aguardando processamento; cresce quando consumo < produção.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Ana deve indexar PDFs síncronos no POST para simplificar o código?

   *Resposta:* Não durante pico: a doc Anthropic alerta que rajadas causam 429 mesmo abaixo do tier médio; fila desacopla e suaviza consumo. [[4]](https://platform.claude.com/docs/en/api/rate-limits) O exemplo enfileira 20 jobs e processa 3 por tick.

2. *Pergunta (falha ou armadilha):* Para que serve a dead letter queue neste desenho?

   *Resposta:* Redirecionar mensagens após falha de entrega persistente, evitando bloquear a fila principal. [[3]](https://developers.cloudflare.com/queues/)

3. *Pergunta (número ou caso novo):* Quantos ticks o mock levou para esvaziar 20 jobs com limite 3 por tick?

   *Resposta:* Sete ticks (`ticks_until_empty`: 7), processando 20 jobs no total (`processed_total`: 20).

## Referências

1. Cloudflare. *Queues — offload work*. https://developers.cloudflare.com/queues/ (acesso em 2026-12-14).
2. Cloudflare. *Batching, retries and delays*. https://developers.cloudflare.com/queues/ (acesso em 2026-12-14).
3. Cloudflare. *Dead Letter Queues*. https://developers.cloudflare.com/queues/ (acesso em 2026-12-14).
4. Anthropic. *Burst rate limits*. https://platform.claude.com/docs/en/api/rate-limits (acesso em 2026-12-14).
5. Anthropic. *Token bucket replenishment*. https://platform.claude.com/docs/en/api/rate-limits (acesso em 2026-12-14).
6. Google Cloud. *Exponential backoff*. https://cloud.google.com/storage/docs/retry-strategy (acesso em 2026-12-14).