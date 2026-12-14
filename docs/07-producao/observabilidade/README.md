---
status: verificado
etapas_criticas: [requisição do usuário, recuperação de contexto, montagem do prompt, chamada ao modelo, resposta entregue]
resumo_modulo: 'Instrumentação por etapas (trace/spans) com latência e tokens para achar se o problema é busca, prompt, modelo ou tool — e alimentar evals em produção.'
revisar_em: 2027-06-14
---

# Observabilidade

## Definição

**Observabilidade**, no contexto de aplicações com modelos de linguagem, é a prática de registrar cada etapa do fluxo — entrada, saída, latência e [tokens](../../01-fundamentos/tokens/README.md) — em estruturas hierárquicas (**Trace** e **Span**) para explicar por que uma resposta falhou ou ficou cara, sem depender só do texto final. Na LangSmith, cada unidade de trabalho (chamada ao modelo, formatação de prompt, recuperação de documentos) vira uma **Run**; as runs de uma mesma operação compõem um trace. [[1]](https://docs.langchain.com/langsmith/observability-concepts) [[2]](https://docs.langchain.com/langsmith/observability-concepts) Padrões abertos como as convenções GenAI do OpenTelemetry nomeiam spans de inferência (`gen_ai.client.inference`) [[4]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md) com operação `chat` [[5]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md) e spans de busca (`gen_ai.retrieval`) com documentos e `top_k`. [[8]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md) [[9]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md)

## Exemplo Real

Rafael mantém um chat de suporte com RAG (cenário ilustrativo). Um usuário reclama que a resposta sobre reembolso “inventou prazo”. Sem trace, ele só vê o JSON final e culpa o modelo. Rafael instrumenta o fluxo com spans sintéticos — no mesmo espírito de uma run LangSmith, que a documentação equipara a um span OpenTelemetry [[11]](https://docs.langchain.com/langsmith/observability-concepts) — e roda dois cenários no script `.cache/examples/observabilidade.py` (Python 3.11, biblioteca padrão, `make example`, 256 MB, 1 CPU, sem rede, 2026-12-14).

No caso *good*, a recuperação devolve dois documentos (`faq-reembolso`, `politica-troca`); o span `chat` gera 85 tokens de saída em ~29,75 ms e o diagnóstico aponta o trace raiz como mais lento (~47,9 ms no agregado). No caso *bad*, `gen_ai.retrieval.documents` fica vazio, o mesmo `top_k` 3 não ajuda, e o modelo responde mais longo (140 tokens, ~49 ms só na inferência). O diagnóstico marca `span-retrieval` como suspeito mesmo não sendo o mais lento em milissegundos — porque zero documentos explica alucinação sem gastar mais tempo na busca. Rafael pergunta: onde colocar os primeiros spans para não perder o fio quando a tool falhar no meio?

## Como Funciona na Prática

Cada turno do usuário vira um **Trace** próprio; para ligar vários turnos numa sessão, Rafael envia `thread_id` em metadados, como a LangSmith descreve para threads multi-turno (uma sequência de traces, não um trace único). [[14]](https://docs.langchain.com/langsmith/observability-concepts) Dentro do trace, cada etapa vira **Span** filho com **gen_ai.operation.name** explícito: `retrieval` na busca (com `gen_ai.retrieval.top_k` e ids e scores nos documentos quando a política permitir), [[8]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md) [[10]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md) um span interno de montagem anotado com `gen_ai.prompt.name` e `gen_ai.prompt.version` quando há template nomeado, [[16]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md) e `chat` na inferência com `gen_ai.usage.input_tokens` e `gen_ai.usage.output_tokens` recomendados. [[6]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md) [[7]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md)

Quando a resposta é ruim, o trace responde três perguntas que o log único não responde: a busca trouxe evidência (documentos vazios no caso *bad*)? o prompt inchou (146 vs 120 tokens de entrada simulados)? a latência dominante está na inferência (span `chat`) ou na orquestração? A documentação da LangSmith posiciona o trace em árvore justamente para depurar falhas e lentidão de uma operação. [[3]](https://docs.langchain.com/langsmith/observability-concepts) Rafael compara timeline: no caso *bad*, 140 tokens de saída sugerem modelo “enchendo lacuna” quando a recuperação falhou — candidato imediato a caso no golden set.

Em produção ele escolheria SDK ou integração automática (LangSmith cita SDK e integrações de framework [[12]](https://docs.langchain.com/langsmith/observability)) mas mantém os mesmos nomes de operação da convenção GenAI para migrar entre backends sem reescrever dashboards. Limites mudam: a LangSmith recusa traces com mais de 25.000 runs — sinal para amostrar ou podar spans barulhentos. [[13]](https://docs.langchain.com/langsmith/observability-concepts)

O exemplo é mock em memória: não envia OTLP nem habilita `gen_ai.retrieval.query.text`, atributo opt-in que a especificação avisa poder conter informação sensível. [[15]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md) Em produção, políticas de retenção e mascaramento vêm antes de ligar esse campo.

## Diagrama

![Observabilidade: requisição passa por recuperação, prompt e modelo; spans alimentam o trace agregado; riscos de retrieval vazio e query sensível](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Requisição do usuário:* inicia o trace com metadados de sessão.
- *Recuperação de contexto:* span `retrieval` com documentos e `top_k`.
- *Montagem do prompt:* tokens de entrada e versão do template.
- *Chamada ao modelo:* span `chat` com latência e tokens de saída.
- *Resposta entregue:* o que o usuário vê após todas as etapas.
- *Trace agregado:* visão para depuração e evals (timeline ou árvore).

## Trade-offs e Armadilhas Comuns

- Logar só a mensagem final do assistente esconde retrieval vazio — o caso *bad* mostra suspeita em `span-retrieval` com latência baixa.
- Span sem `gen_ai.operation.name` mistura busca e chat nos dashboards OTel. [[8]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md)
- Trace com dezenas de milhares de spans internos pode bater limites do backend (25.000 runs na LangSmith). [[13]](https://docs.langchain.com/langsmith/observability-concepts)
- Gravar query completa em `gen_ai.retrieval.query.text` é opt-in e sensível; prefira ids e scores nos documentos. [[15]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md) [[10]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md)
- Observabilidade não substitui eval: traces alimentam o golden set, mas não medem qualidade sozinhos.
- Os milissegundos e contagens do script são sintéticos (valores sujeitos a mudança a partir de 2026-12-14).

## Termos Novos

- **Observabilidade** — prática de instrumentar fluxos com LLM para ver etapas, latência e tokens e isolar falhas além da resposta final.
- **Trace** — coleção hierárquica de spans que descreve uma operação de ponta a ponta (por exemplo um turno de chat com RAG).
- **Span** — registro de uma etapa dentro do trace, com duração, atributos e tokens quando aplicável; equivale conceitualmente a uma run na LangSmith.
- **Run** — na LangSmith, uma unidade de trabalho (modelo, tool, retrieval) associada a um trace por trace id.
- **gen_ai.operation.name** — atributo OpenTelemetry que identifica o tipo de operação (`chat`, `retrieval`, etc.) para agregação e alertas.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Rafael deve logar o texto completo da pergunta do usuário em todo span de retrieval para depurar mais rápido?

   *Resposta:* Não como padrão. `gen_ai.retrieval.query.text` é opt-in e pode carregar dado sensível na especificação OpenTelemetry; o doc recomenda ids e scores nos documentos. [[15]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md) [[10]](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md) O ganho de depuração não compensa expor PII em logs.

2. *Pergunta (falha ou armadilha):* Por que o caso *bad* aponta `span-retrieval` como suspeito mesmo quando o span `chat` é mais lento em milissegundos?

   *Resposta:* Porque zero documentos retornados explica resposta ruim sem depender só da latência: o diagnóstico prioriza evidência ausente na busca. O modelo ainda gasta mais tokens de saída (140 vs 85) tentando preencher lacuna — sinal para o golden set, não prova de lentidão na retrieval.

3. *Pergunta (número ou caso novo):* Quantos tokens de entrada simulados o span de prompt teve no caso *good* e qual limite de runs por trace a LangSmith menciona?

   *Resposta:* 146 tokens de entrada no prompt no caso *good* (contexto maior com dois documentos). A LangSmith rejeita traces acima de 25.000 runs — o doc cita isso para justificar amostragem ou poda de spans barulhentos. [[13]](https://docs.langchain.com/langsmith/observability-concepts)

## Referências

1. LangChain. *Observability concepts — Runs*. https://docs.langchain.com/langsmith/observability-concepts (acesso em 2026-12-14).
2. LangChain. *Observability concepts — Traces*. https://docs.langchain.com/langsmith/observability-concepts (acesso em 2026-12-14).
3. LangChain. *Observability concepts — Compare traces*. https://docs.langchain.com/langsmith/observability-concepts (acesso em 2026-12-14).
4. OpenTelemetry. *Semantic conventions for generative AI client inference*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md (acesso em 2026-12-14).
5. OpenTelemetry. *gen_ai.operation.name (chat)*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md (acesso em 2026-12-14).
6. OpenTelemetry. *gen_ai.usage.input_tokens*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md (acesso em 2026-12-14).
7. OpenTelemetry. *gen_ai.usage.output_tokens*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md (acesso em 2026-12-14).
8. OpenTelemetry. *Span gen_ai.retrieval*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md (acesso em 2026-12-14).
9. OpenTelemetry. *gen_ai.retrieval.top_k*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md (acesso em 2026-12-14).
10. OpenTelemetry. *gen_ai.retrieval.documents*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md (acesso em 2026-12-14).
11. LangChain. *Observability concepts — run as span*. https://docs.langchain.com/langsmith/observability-concepts (acesso em 2026-12-14).
12. LangChain. *LangSmith Observability — Set up tracing*. https://docs.langchain.com/langsmith/observability (acesso em 2026-12-14).
13. LangChain. *Trace run limit*. https://docs.langchain.com/langsmith/observability-concepts (acesso em 2026-12-14).
14. LangChain. *Threads — thread_id*. https://docs.langchain.com/langsmith/observability-concepts (acesso em 2026-12-14).
15. OpenTelemetry. *gen_ai.retrieval.query.text*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/retrieval.md (acesso em 2026-12-14).
16. OpenTelemetry. *gen_ai.prompt.name*. https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/client-inference.md (acesso em 2026-12-14).