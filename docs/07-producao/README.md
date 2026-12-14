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

_A preencher quando o módulo tiver ao menos dois conceitos escritos._
