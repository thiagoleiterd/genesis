# Genesis

Base de conhecimento prática e visual sobre Engenharia de IA Aplicada. Cada conceito parte de um problema real de engenharia, vem com um diagrama no estilo Excalidraw, termos novos explicados e fontes auditáveis (documentação oficial, especificações, papers e livros).

O escopo segue o [roadmap de IA aplicada](https://ganeko-roadmap.yudiganeko.workers.dev/): 8 módulos e 44 conceitos, cada um com seu próprio documento.

## Onde ler

| Módulo | Conteúdo |
| --- | --- |
| [01 · Fundamentos](docs/01-fundamentos/README.md) | tokens, amostragem, prompting, contexto, alucinação, embeddings |
| [02 · RAG](docs/02-rag/README.md) | chunking, busca, reranking, citações |
| [03 · Agentes](docs/03-agentes/README.md) | tool use, agentes, MCP, workflows |
| [04 · Evals](docs/04-evals/README.md) | golden set, LLM-as-judge, métricas |
| [05 · Custo e latência](docs/05-custo-e-latencia/README.md) | modelo, streaming, cache, batch |
| [06 · Segurança](docs/06-seguranca/README.md) | prompt injection, permissões, guardrails, PII |
| [07 · Produção](docs/07-producao/README.md) | observabilidade, retries, limites, filas |

Cada pasta de módulo tem um resumo e um diagrama que agrupa os diagramas dos conceitos, atualizados a cada conceito novo. Veja o andamento no [ROADMAP](ROADMAP.md) e os termos no [GLOSSARY](GLOSSARY.md).

## Como contribuir (autor e agentes)

```bash
make setup        # uv sync + npm ci (diagramas)
make check        # testes, ruff, mypy, saídas geradas em dia e lint
make lint-online  # confere links e trechos citados
make build        # regenera glossário, diagramas, módulos e tabela do roadmap
```

Fluxo de um conceito: `create-concept-doc` → `create-excalidraw-diagram` → `update-module-overview` → `verify-concept` (skills em `.cursor/skills/`, regras em `.cursor/rules/`). Detalhes do desenho do projeto em [docs/_meta/plano.md](docs/_meta/plano.md).
