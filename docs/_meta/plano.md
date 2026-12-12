# Plano do projeto Genesis

## Objetivo

Criar uma base de conhecimento prática, visual e autocontida sobre Engenharia de IA Aplicada, em que cada conceito do [roadmap](https://ganeko-roadmap.yudiganeko.workers.dev/) é explicado a partir de seu uso real em sistemas, com um diagrama simplificado (estética Excalidraw), termos novos explicados e fontes confiáveis e auditáveis.

## Princípios

1. **Definir, exemplificar, explicar:** todo doc abre com a definição do conceito, mostra um exemplo realista e só então explica o mecanismo, em texto narrativo.
2. **Visualização clara:** um diagrama por conceito, sem omitir etapas críticas, em `.excalidraw` válido com SVG exportado.
3. **Zero jargão solto:** todo termo novo é explicado na primeira aparição e indexado no `GLOSSARY.md` (gerado).
4. **Fontes auditáveis:** cada afirmação factual aponta para fonte lida, com localizador, trecho curto e data de acesso.
5. **Qualidade verificável, uma tarefa por vez:** lint automático, auditoria das fontes, checklist e um quiz de 3 perguntas, respondido pela IA e gravado no próprio doc, antes de marcar um card como verificado. Cada pedido percorre o fluxo inteiro do card; o autor revisa o Markdown e o diagrama no final.

## Escopo

7 módulos e 39 cards (um documento por card), definidos em `scripts/data/roadmap.yaml` a partir do site do roadmap: Fundamentos (8), RAG (7), Agentes (6), Evals (5), Custo e latência (5), Segurança (4), Produção (4). Os 6 projetos práticos do site ficam como trabalho futuro (listados no `ROADMAP.md`).

Releases são ordem de prioridade: R1 Fundação e Piloto (12 cards, começa por `tokens`), R2 Core (15) e R3 Confiabilidade e Escala (12). A ordem real respeita os pré-requisitos de cada card.

## Estrutura

```text
docs/<módulo>/README.md                 # resumo do módulo (tabela gerada + parágrafo de conexão)
docs/<módulo>/diagram.{spec.yaml,excalidraw,svg}   # agrupamento dos diagramas dos conceitos (gerado)
docs/<módulo>/<card>/README.md          # doc do conceito (front matter enxuto + 8 seções, incluindo o Quiz antes das Referências)
docs/<módulo>/<card>/sources.yaml       # fontes e registro de afirmações
docs/<módulo>/<card>/diagram.*          # spec (à mão) + excalidraw/svg (gerados)
scripts/                                # lint, build, gerador e renderizador de diagramas, testes
.cursor/rules, .cursor/skills           # harness para o Cursor
```

## Harness

- **Regras** (`.cursor/rules/`): `genesis-core`, `doc-template`, `sources-auditaveis`, `module-overview`, `diagram-excalidraw`.
- **Skills** (`.cursor/skills/`): `create-concept-doc`, `create-excalidraw-diagram`, `update-module-overview`, `verify-concept`, adaptadas de `lesson`, `arch-maps` e `quiz` do repositório YudiG12/ganeko-skills.
- **Hooks** (`.cursor/hooks.json`): bloqueio de edição em arquivos gerados, aprovação obrigatória para commit, push e operações de histórico, formatação com ruff após editar Python e devolução dos erros do lint após editar um doc.
- **Subagente** (`.cursor/agents/source-auditor.md`): revisor independente das fontes, usado pelo `verify-concept`.
- **Qualidade do código dos scripts:** ruff (lint e formatação), mypy e pytest, todos em `make check`.
- **Scripts:** `lint.py` (estrutura, fontes, diagramas; `--online` confere links e trechos), `build.py` (glossário, módulos, tabela do roadmap, diagramas; `--check`), `excalidraw_gen.py` (spec → `.excalidraw`), `render_diagram.mjs` (`.excalidraw` → SVG e PNG via Chrome headless), `check_seeds.py` (saúde das fontes-semente do site).
- **Estados de um card:** `todo → rascunho → fontes_ok → diagrama_ok → verificado`.
- **Definição de pronto:** `make check` e `make lint-online` sem erros, módulo e glossário regenerados, auditoria das fontes aprovada e seção Quiz com as três perguntas respondidas; a revisão do autor (texto e diagrama) acontece em seguida e ajustes repetem as verificações.

## Ritual por card

As cinco etapas abaixo rodam em sequência, sem pausas; o autor revisa o resultado no final.

1. **Pull:** um card do `ROADMAP.md`, respeitando pré-requisitos.
2. **Doc:** `create-concept-doc` (pesquisa e leitura das fontes antes de escrever).
3. **Diagrama:** `create-excalidraw-diagram` (spec → render → revisão visual).
4. **Módulo:** `update-module-overview`.
5. **Verificação:** `verify-concept` (lint, conferência das fontes, checklist e quiz respondido pela IA e gravado no doc); só então o card vira `verificado`.
6. **Revisão do autor:** o autor lê o Markdown e o diagrama e aprova ou pede ajustes.
