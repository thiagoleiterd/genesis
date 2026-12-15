# 04 · Evals

Como saber se uma mudança melhorou ou piorou o sistema: conjuntos de teste fixos, avaliação por modelo, métricas de busca, rubricas e execução no CI.

![Mapa do módulo Evals](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Golden set](golden-set/README.md) | R1 | verificado | O que é um golden set: casos de teste fixos, cada um com o resultado esperado, rodados antes e depois de cada mudança. Mostra duas versões de um agente comparadas em 16 casos, por que um total igual ou próximo esconde casos que trocaram de lado, por que o conjunto precisa de casos nos dois sentidos e como cada falha nova vira um caso. |
| [LLM-as-judge](llm-as-judge/README.md) | R1 | verificado | Quando o corretor de código não basta, um modelo (ou simulador com rubrica) julga textos contra critérios fixos; o juiz precisa ser calibrado contra rótulos humanos antes de escalar no golden set. |
| [Evals no CI](evals-no-ci/README.md) | R3 | verificado | Evals no CI rodam o golden set (e métricas associadas) em cada PR que mexe em prompt, modelo ou busca, e bloqueiam merge se a taxa cair abaixo do baseline. |
| [Métricas de retrieval](metricas-de-retrieval/README.md) | R2 | verificado | Métricas offline (precision@k, recall@k, MRR) medem se a busca traz os chunks certos e em que posição, separando falha de retrieval da geração no RAG. |
| [Rubricas](rubricas/README.md) | R3 | verificado | Rubrica quebra 'a resposta está boa?' em critérios binários observáveis (citou prazo? prometeu ação?), alinhando juiz LLM e humano. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

O [Golden set](golden-set/README.md) é o ponto de partida: casos fixos com resultado esperado, rodados antes e depois de cada mudança, com um corretor que compara a saída real ao esperado. O doc mostra por que um acerto agregado parecido esconde regressões (um caso melhora, outro piora) e por que cada falha nova deveria virar caso — a mesma lógica que o módulo de [alucinação](../01-fundamentos/alucinacao/README.md) já apontava quando pede conjunto de teste.

Quando a resposta certa não cabe num `assert` de código, entra o [LLM-as-judge](llm-as-judge/README.md): um modelo (ou simulador com rubrica) julga textos contra critérios fixos, mas só depois de calibrar contra rótulos humanos no golden set. As [Rubricas](rubricas/README.md) quebram “a resposta está boa?” em critérios binários observáveis (citou prazo? prometeu ação?), para o juiz LLM e o revisor humano aplicarem a mesma lista.

No RAG, erro de geração e erro de busca se misturam na conversa; as [Métricas de retrieval](metricas-de-retrieval/README.md) medem offline se os chunks certos aparecem e em que posição (precision@k, recall@k, MRR), usando a [busca vetorial](../02-rag/busca-vetorial/README.md) como alvo e o golden set como hábito de comparar versões. Elas alimentam o mesmo ciclo de melhoria que as evals de ponta a ponta.

[Evals no CI](evals-no-ci/README.md) fecha o módulo: o golden set (e as métricas associadas) roda em cada PR que mexe em prompt, modelo ou índice, e o merge só segue se a taxa ficar no baseline — o oposto de “testei no chat e parecia melhor”.
