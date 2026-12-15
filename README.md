<p align="center">
  <img src="assets/genesis-logo.png" alt="Logo do Genesis: letra G estilizada com circuito neural em gradiente roxo e ciano" width="240">
</p>

# Genesis

Uma base de conhecimento prática e visual para **descomplicar a Engenharia de IA Aplicada e acelerar o desenvolvimento com IA**. Entendendo melhor os conceitos daquilo que usamos no dia a dia, conseguiremos fazer as perguntas certas, encontrar soluções e construir aplicações mais confiáveis, produtivas e previsíveis.

O conteúdo segue o [roadmap de IA aplicada](https://ganeko-roadmap.yudiganeko.workers.dev/).

## Estrutura de cada tópico

Cada tópico abordado segue sempre a mesma ordem:

- **Definição** do conceito, sem jargão solto (termos novos explicados na primeira aparição);
- **Exemplo real** com números ou código executado (não cenário inventado);
- **Mecanismo** em narrativa contínua, retomando o exemplo;
- **Diagrama** na estética excalidraw, uma figura por conceito;
- **Trade-offs**, termos indexados e **quiz** de três perguntas;
- **Fontes** com marcadores e registro.

O tópico só é marcado como `verificado` depois de lint, auditoria independente das fontes e revisão do texto e do diagrama.

## Módulos

| Módulo | Conteúdo |
| --- | --- |
| [01 · Fundamentos](docs/01-fundamentos/README.md) | tokens, amostragem, prompting, contexto, alucinação, embeddings, structured output |
| [02 · RAG](docs/02-rag/README.md) | chunking, busca, reranking, vector DB, citações, multimodal |
| [03 · Agentes](docs/03-agentes/README.md) | tool use, agentes, MCP, workflows |
| [04 · Evals](docs/04-evals/README.md) | golden set, LLM-as-judge, métricas |
| [05 · Custo e latência](docs/05-custo-e-latencia/README.md) | modelo, streaming, cache, batch |
| [06 · Segurança](docs/06-seguranca/README.md) | prompt injection, permissões, guardrails, PII |
| [07 · Produção](docs/07-producao/README.md) | observabilidade, retries, limites, filas |
| [08 · Harness](docs/08-harness/README.md) | runtime ao redor do modelo, instruções/skills, memória, sandbox, hooks |

## Harness do repositório

O harness de engenharia inclui:

- **Regras** (`.cursor/rules/`): tom e estrutura dos docs, fontes auditáveis, diagramas, exemplos só via docker;
- **Skills** (`.cursor/skills/`): fluxo por card: `create-concept-doc` → `create-excalidraw-diagram` → `update-module-overview` → `verify-concept`;
- **Hooks** (`.cursor/hooks/`): impede editar artefatos gerados; roda lint ao salvar um documento; formata python com ruff; bloqueia exemplo no host;
- **Subagente** `source-auditor` (`.cursor/agents/`): segunda leitura das fontes na verificação;
- **Scripts** (`scripts/`): `build.py` (glossário, módulos, roadmap, diagramas), `lint.py`, gerador/render de diagramas, `run_example.py` (docker com limites de CPU/RAM/rede).
- **Comandos** (`Makefile`): `make check` antes de fechar um card; `make harness-score` para [maturidade do harness](https://github.com/paladini/harness-score).

Mapa completo: [docs/_meta/plano.md](docs/_meta/plano.md). Instruções para agentes: [AGENTS.md](AGENTS.md).

## Desenvolvimento

```bash
make setup        # dependências (uv + npm)
make check        # testes, tipos, build --check, lint
make lint-online  # links e trechos das fontes
make build        # glossário, diagramas, tabelas do roadmap
```
