---
status: verificado
etapas_criticas: [fila, lote, processamento, resultados, polling, custo]
resumo_modulo: "Enfileirar milhares de requisições assíncronas com desconto (~50%) quando a resposta imediata não é necessária."
revisar_em: 2027-06-14
---

# Batch

## Definição

**Batch** (processamento em lote) é o padrão de agrupar muitas requisições independentes a um modelo de linguagem para processamento assíncrono, em vez de chamadas síncronas uma a uma — típico em indexação, evals offline e rotinas noturnas. A API de lotes da Anthropic promete metade do custo e maior throughput, com conclusão na maioria dos casos em até uma hora. [[1]](https://platform.claude.com/docs/en/build-with-claude/batch-processing)

## Exemplo Real

Marina precisa classificar 200 tickets sintéticos para um relatório (cenário ilustrativo), sem usuário esperando na tela. Ela compara preço síncrono versus fila batch com desconto de 50% da documentação Anthropic (2026-12-14, sujeito a mudança). [[1]](https://platform.claude.com/docs/en/build-with-claude/batch-processing)

Script stdlib simula a fila (`make example`, Docker, 256 MB, sem rede, 2026-12-14):

```
requisicoes 200
custo_sincrono_usd 0.4
custo_batch_usd 0.2
economia_pct 50.0
tempo_fila_simulado_s 0.107
```

A economia bate 50% no mock; o tempo simulado da fila é só ilustrativo (milissegundos), porque em produção a Anthropic cita conclusão típica em menos de 1 hora. [[2]](https://platform.claude.com/docs/en/build-with-claude/batch-processing) Marina pergunta quando batch é proibido.

## Como Funciona na Prática

O cliente monta uma lista de requisições (cada uma com `custom_id` e parâmetros de Messages API), cria o lote e recebe um id com status `in_progress`. [[4]](https://platform.claude.com/docs/en/build-with-claude/batch-processing) O provedor processa pedidos em paralelo; você faz **polling** (consultas periódicas de status) até `ended` e baixa resultados (disponíveis por 29 dias após criação, segundo a documentação).

O desconto de 50% troca latência por custo: não serve para chat interativo — alinha com [streaming](../streaming/README.md), que assume resposta imediata. Lotes expiram se não terminarem em 24 horas. [[3]](https://platform.claude.com/docs/en/build-with-claude/batch-processing) Parâmetros de latência síncrona (como fast mode) não se aplicam.

Como padrão neutro, um Job no Kubernetes também representa trabalho em lote: executar um ou mais pods até um número bem-sucedido e terminar, inclusive com pods em paralelo. [[5]](https://kubernetes.io/docs/concepts/workloads/controllers/job/) [[6]](https://kubernetes.io/docs/concepts/workloads/controllers/job/) A ideia é a mesma — enfileirar unidades de trabalho e só depois consumir o resultado — embora a implementação da API de IA seja específica do fornecedor.

Para lotes com o mesmo contexto longo, a documentação sugere TTL de cache de 1 h em [prompt caching](../prompt-caching/README.md), porque o processamento pode passar de 5 minutos.

## Diagrama

![Batch: fila vira lote assíncrono, polling até resultados com desconto de custo](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Fila:* requisições independentes acumuladas.
- *Lote:* pacote enviado à API Batch.
- *Processamento:* execução assíncrona pelo provedor.
- *Polling:* verificação de status até `ended`.
- *Resultados:* arquivos por `custom_id`.
- *Custo:* desconto documentado (~50%) versus síncrono.

## Trade-offs e Armadilhas Comuns

- Não usar para UX em tempo real; latência é horas, não milissegundos.
- Prazo de 24 h: jobs longos demais expiram; monitore taxa de falha.
- Validação de parâmetros é assíncrona — teste primeiro na API síncrona.
- Desconto simulado não inclui armazenamento nem reprocessamento de falhas.
- Fonte neutra (recurso Job do Kubernetes) ilustra o padrão fila/trabalho; SLAs vêm só do provedor de IA.

## Termos Novos

- **Batch** — envio de múltiplas requisições de modelo para processamento assíncrono com preço e throughput diferenciados.
- **Polling** — consultas repetidas ao status do lote até a conclusão do processamento.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina quer reduzir custo dos 200 tickets e também melhorar TTFB do chat. Batch resolve os dois?

   *Resposta:* Só o custo offline dos 200 tickets. Batch troca latência por ~50% de desconto; chat precisa de caminho síncrono/streaming, não de fila horária.

2. *Pergunta (falha ou armadilha):* Um lote ficou `in_progress` por 25 horas. O que a documentação diz que acontece?

   *Resposta:* Batches expiram se o processamento não completar em 24 horas. [[3]](https://platform.claude.com/docs/en/build-with-claude/batch-processing)

3. *Pergunta (número, limite ou caso novo):* No exemplo simulado, qual economia percentual e qual custo batch versus síncrono?

   *Resposta:* 50% de economia; US$ 0,2 batch versus US$ 0,4 síncrono para 200 requisições fictícias. Preços reais dependem do modelo e da tabela vigente em 2026-12-14.

## Referências

1. Anthropic. *Batch processing*, Message Batches API. https://platform.claude.com/docs/en/build-with-claude/batch-processing (acesso em 2026-12-14).
2. Anthropic. *Batch processing*, tempo de conclusão. https://platform.claude.com/docs/en/build-with-claude/batch-processing (acesso em 2026-12-14).
3. Anthropic. *Batch processing*, expiração 24 h. https://platform.claude.com/docs/en/build-with-claude/batch-processing (acesso em 2026-12-14).
4. Anthropic. *Batch processing*, padrão assíncrono. https://platform.claude.com/docs/en/build-with-claude/batch-processing (acesso em 2026-12-14).
5. Kubernetes. *Job*, conceito. https://kubernetes.io/docs/concepts/workloads/controllers/job/ (acesso em 2026-12-14).
6. Kubernetes. *Job*, execução paralela. https://kubernetes.io/docs/concepts/workloads/controllers/job/ (acesso em 2026-12-14).