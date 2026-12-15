# 05 · Custo e latência

Como reduzir custo e latência sem perder qualidade: escolha de modelo, streaming, contexto enxuto, cache de prompt e processamento em lote.

![Mapa do módulo Custo e latência](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Escolha de modelo](escolha-de-modelo/README.md) | R2 | verificado | Trocar o modelo por etapa conforme dificuldade: medir com golden set, comparar custo e acurácia, e rotear tarefas baratas para modelos menores. |
| [Streaming](streaming/README.md) | R1 | verificado | Entrega tokens conforme são gerados (SSE), melhorando a percepção de velocidade sem encurtar o tempo total de geração. |
| [Context engineering](context-engineering/README.md) | R3 | verificado | Curar o que entra na janela a cada turno: menos tokens de alto sinal, resumos e carga just-in-time em agentes longos. |
| [Prompt caching](prompt-caching/README.md) | R2 | verificado | Reaproveitar prefixos repetidos (system, tools, docs) com cache da API, cortando custo e tempo até processar a parte nova. |
| [Batch](batch/README.md) | R3 | verificado | Enfileirar milhares de requisições assíncronas com desconto (~50%) quando a resposta imediata não é necessária. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

O módulo ataca custo e latência por camadas que se combinam: [streaming](streaming/README.md) reduz a espera percebida; [escolha de modelo](escolha-de-modelo/README.md) roteia cada etapa com golden set; [prompt caching](prompt-caching/README.md) evita reprocessar prefixos iguais; [context engineering](context-engineering/README.md) enxuga o que entra na janela a cada turno de agente; [batch](batch/README.md) desconta trabalho offline sem SLA interativo.

[Tokens](../01-fundamentos/tokens/README.md) e [janela de contexto](../01-fundamentos/janela-de-contexto/README.md) explicam a fatura e o teto de atenção por trás dessas táticas.
