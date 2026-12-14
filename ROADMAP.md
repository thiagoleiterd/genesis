# Roadmap do Genesis

Cada card do [roadmap de IA aplicada](https://ganeko-roadmap.yudiganeko.workers.dev/) vira um documento em `docs/<módulo>/<card>/`. O roadmap do site define o escopo (7 módulos, 39 cards, mais o módulo Harness, acrescentado depois, com 5 cards); as referências dele são apenas sementes de pesquisa, e cada doc cita as fontes que de fato leu.

## Estado dos cards

A tabela abaixo é gerada por `make build` a partir do front matter dos docs e de `scripts/data/roadmap.yaml`. Não edite à mão.

<!-- auto:estado:start -->
Progresso: **44/44** cards verificados.

| Módulo | Card | Release | Pré-requisitos | Estado | Fontes-semente | Fonte neutra extra |
| --- | --- | --- | --- | --- | --- | --- |
| 01-fundamentos | [Tokens](docs/01-fundamentos/tokens/README.md) | R1 | — | verificado | 2/3 ok (1 video) | — |
| 01-fundamentos | [Temperatura e top-p](docs/01-fundamentos/temperatura-e-top-p/README.md) | R1 | tokens | verificado | 1/2 ok (1 video) | sim |
| 01-fundamentos | [Prompting](docs/01-fundamentos/prompting/README.md) | R2 | tokens | verificado | 2/2 ok | — |
| 01-fundamentos | [Fine-tuning](docs/01-fundamentos/fine-tuning/README.md) | R3 | prompting | verificado | 2/3 ok (1 paga_login) | — |
| 01-fundamentos | [Janela de contexto](docs/01-fundamentos/janela-de-contexto/README.md) | R2 | tokens | verificado | 1/2 ok (1 video) | — |
| 01-fundamentos | [Alucinação](docs/01-fundamentos/alucinacao/README.md) | R2 | janela-de-contexto, temperatura-e-top-p | verificado | 2/2 ok | — |
| 01-fundamentos | [Structured output](docs/01-fundamentos/structured-output/README.md) | R2 | prompting | verificado | 2/2 ok | — |
| 01-fundamentos | [Embeddings](docs/01-fundamentos/embeddings/README.md) | R1 | tokens | verificado | 3/3 ok | — |
| 02-rag | [Chunking](docs/02-rag/chunking/README.md) | R1 | embeddings | verificado | 2/2 ok | — |
| 02-rag | [Vector database](docs/02-rag/vector-database/README.md) | R2 | busca-vetorial, chunking | verificado | 2/2 ok | — |
| 02-rag | [Reranking](docs/02-rag/reranking/README.md) | R2 | busca-vetorial | verificado | 2/2 ok | — |
| 02-rag | [RAG multimodal](docs/02-rag/rag-multimodal/README.md) | R3 | embeddings, chunking | verificado | 3/3 ok | sim |
| 02-rag | [Busca vetorial](docs/02-rag/busca-vetorial/README.md) | R1 | embeddings | verificado | 2/2 ok | — |
| 02-rag | [Busca híbrida (BM25)](docs/02-rag/busca-hibrida-bm25/README.md) | R2 | busca-vetorial | verificado | 2/2 ok | — |
| 02-rag | [Citações](docs/02-rag/citacoes/README.md) | R2 | chunking, alucinacao | verificado | 1/1 ok | sim |
| 03-agentes | [Tool use](docs/03-agentes/tool-use/README.md) | R1 | tokens | verificado | 1/1 ok | — |
| 03-agentes | [Agentes](docs/03-agentes/agentes/README.md) | R1 | tool-use | verificado | 3/3 ok | — |
| 03-agentes | [Multi-agente](docs/03-agentes/multi-agente/README.md) | R3 | agentes, janela-de-contexto | verificado | 2/2 ok | — |
| 03-agentes | [MCP](docs/03-agentes/mcp/README.md) | R2 | tool-use | verificado | 1/3 ok (2 redirect) | — |
| 03-agentes | [Workflows](docs/03-agentes/workflows/README.md) | R2 | agentes | verificado | 4/4 ok | — |
| 03-agentes | [Human-in-the-loop](docs/03-agentes/human-in-the-loop/README.md) | R3 | workflows | verificado | 1/1 ok | sim |
| 04-evals | [Golden set](docs/04-evals/golden-set/README.md) | R1 | — | verificado | 2/2 ok | — |
| 04-evals | [LLM-as-judge](docs/04-evals/llm-as-judge/README.md) | R1 | golden-set | verificado | 3/3 ok | — |
| 04-evals | [Evals no CI](docs/04-evals/evals-no-ci/README.md) | R3 | golden-set, llm-as-judge | verificado | 2/2 ok | — |
| 04-evals | [Métricas de retrieval](docs/04-evals/metricas-de-retrieval/README.md) | R2 | busca-vetorial, golden-set | verificado | 2/2 ok | — |
| 04-evals | [Rubricas](docs/04-evals/rubricas/README.md) | R3 | llm-as-judge | verificado | 2/2 ok | — |
| 05-custo-e-latencia | [Escolha de modelo](docs/05-custo-e-latencia/escolha-de-modelo/README.md) | R2 | golden-set | verificado | 1/2 ok (1 redirect) | — |
| 05-custo-e-latencia | [Streaming](docs/05-custo-e-latencia/streaming/README.md) | R1 | tokens | verificado | 2/2 ok | — |
| 05-custo-e-latencia | [Context engineering](docs/05-custo-e-latencia/context-engineering/README.md) | R3 | janela-de-contexto, agentes | verificado | 1/1 ok | — |
| 05-custo-e-latencia | [Prompt caching](docs/05-custo-e-latencia/prompt-caching/README.md) | R2 | janela-de-contexto | verificado | 1/1 ok | — |
| 05-custo-e-latencia | [Batch](docs/05-custo-e-latencia/batch/README.md) | R3 | tokens | verificado | 1/1 ok | sim |
| 06-seguranca | [Prompt injection](docs/06-seguranca/prompt-injection/README.md) | R1 | tool-use | verificado | 3/3 ok | — |
| 06-seguranca | [Permissões de tools](docs/06-seguranca/permissoes-de-tools/README.md) | R3 | tool-use, prompt-injection, mcp | verificado | 1/2 ok (1 redirect) | sim |
| 06-seguranca | [Guardrails](docs/06-seguranca/guardrails/README.md) | R2 | prompt-injection | verificado | 3/3 ok | — |
| 06-seguranca | [PII](docs/06-seguranca/pii/README.md) | R3 | guardrails | verificado | 1/1 ok | sim |
| 07-producao | [Observabilidade](docs/07-producao/observabilidade/README.md) | R1 | tokens | verificado | 2/3 ok (1 quebrada) | — |
| 07-producao | [Retries e fallbacks](docs/07-producao/retries-e-fallbacks/README.md) | R2 | — | verificado | 2/2 ok | sim |
| 07-producao | [Rate limits](docs/07-producao/rate-limits/README.md) | R3 | retries-e-fallbacks | verificado | 2/2 ok | sim |
| 07-producao | [Filas e picos](docs/07-producao/filas-e-picos/README.md) | R3 | rate-limits | verificado | 1/1 ok | sim |
| 08-harness | [Anatomia do harness](docs/08-harness/anatomia-do-harness/README.md) | R2 | agentes, tool-use, janela-de-contexto | verificado | — | sim |
| 08-harness | [Instruções e skills](docs/08-harness/instrucoes-e-skills/README.md) | R2 | anatomia-do-harness | verificado | — | sim |
| 08-harness | [Memória e estado](docs/08-harness/memoria-e-estado/README.md) | R3 | anatomia-do-harness, janela-de-contexto | verificado | — | sim |
| 08-harness | [Sandbox e ambiente](docs/08-harness/sandbox-e-ambiente/README.md) | R3 | anatomia-do-harness, permissoes-de-tools | verificado | — | sim |
| 08-harness | [Verificação e hooks](docs/08-harness/verificacao-e-hooks/README.md) | R3 | anatomia-do-harness, golden-set | verificado | — | sim |
<!-- auto:estado:end -->

Legenda do estado: a fazer → rascunho → fontes ok → diagrama ok → verificado. Um card só é `verificado` depois de `make check`, `make lint-online`, auditoria das fontes e do quiz de 3 perguntas, respondido pela IA e gravado no doc. A revisão do autor (texto e diagrama) vem em seguida e ajustes repetem essas verificações.

## Releases (ordem de prioridade)

- **R1 Fundação e Piloto:** 12 cards; o primeiro é `tokens` (piloto do fluxo).
- **R2 Core:** 17 cards.
- **R3 Confiabilidade e Escala:** 15 cards.

A ordem de execução respeita os pré-requisitos da tabela: um card só é escrito depois que os seus pré-requisitos existem.

## Fontes-semente

`make seeds` verifica as referências do site e grava `scripts/data/seeds-health.json`. Classes: `ok`, `redirect` (usar a URL final), `bloqueada`, `video` (só complementa, exige corroboração textual), `paga_login` e `quebrada`. A coluna "Fonte neutra extra" marca os cards que hoje só têm fontes de um fornecedor, um vídeo ou uma ferramenta e que precisam de ao menos uma fonte neutra (paper, especificação ou livro).

## Projetos práticos (futuro)

Fora do escopo atual. Previstos no roadmap do site:

- RAG de uma base de conhecimento
- Servidor MCP para o seu RAG
- Evals do seu RAG
- Cortar custo e latência
- Atacar o próprio agente
- Colocar o RAG em produção
