# 07 · Produção

Como manter o sistema funcionando com usuários reais: observabilidade, retries e fallbacks, limites de taxa e filas para absorver picos.

![Mapa do módulo Produção](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Observabilidade](observabilidade/README.md) | R1 | verificado | Instrumentação por etapas (trace/spans) com latência e tokens para achar se o problema é busca, prompt, modelo ou tool — e alimentar evals em produção. |
| [Retries e fallbacks](retries-e-fallbacks/README.md) | R2 | verificado | Retry com backoff em falhas transitórias (429/529/5xx) e fallback para outro modelo ou provedor quando o primário esgota tentativas — sem repetir ações destrutivas. |
| [Rate limits](rate-limits/README.md) | R3 | verificado | Limites de RPM e tokens (token bucket) no provedor e no app; 429 com retry-after vs spend cap sem header — alinhado ao card de retries. |
| [Filas e picos](filas-e-picos/README.md) | R3 | verificado | Desacoplar trabalho pesado da requisição HTTP com fila e workers no ritmo dos rate limits — absorve picos sem derrubar a API. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

A [Observabilidade](observabilidade/README.md) responde primeiro “onde quebrou?”: traces e spans por etapa (recuperação, prompt, inferência, tool) com latência e [tokens](../01-fundamentos/tokens/README.md), para não culpar o modelo quando a busca voltou vazia. O mesmo registro vira matéria para novos casos no [golden set](../04-evals/golden-set/README.md) quando um padrão de falha aparece em produção.

[Retries e fallbacks](retries-e-fallbacks/README.md) tratam o que é transitório: backoff em 429, 529 e 5xx, fallback para outro modelo ou provedor quando o primário esgota tentativas, sem repetir tool destrutiva na segunda tentativa.

[Rate limits](rate-limits/README.md) amarra o ritmo do app ao teto do provedor (RPM, tokens por minuto, token bucket no serviço): 429 com `retry-after` pede espera; spend cap sem header pede outra política. O card se encaixa no de retries — retry cego em cima de limite vira tempestade.

[Filas e picos](filas-e-picos/README.md) desacopla trabalho pesado da requisição HTTP: a API enfileira, workers consomem no ritmo que os rate limits permitem e picos não derrubam a face síncrona. Observabilidade mostra fila crescendo; retries sozinhos não absorvem um pico sustentado.
