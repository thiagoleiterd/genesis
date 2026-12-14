# Genesis — instruções para agentes

Base de conhecimento prática e visual sobre Engenharia de IA Aplicada, em pt-BR. Cada um dos 44 cards do roadmap (8 módulos) vira um documento próprio, com diagrama Excalidraw, termos novos explicados e fontes auditáveis. Este arquivo é o mapa; as regras completas estão em `.cursor/rules/` e os fluxos em `.cursor/skills/`.

## Estrutura

- `scripts/data/roadmap.yaml`: cards, módulos, releases e pré-requisitos (fonte de verdade do escopo).
- `ROADMAP.md`: estado de cada card (tabela gerada) e projetos futuros.
- `docs/<módulo>/README.md` e `diagram.*`: resumo e diagrama do módulo (gerados a partir dos docs; o diagrama agrupa os dos conceitos).
- `docs/<módulo>/<card>/`: `README.md` (doc do conceito), `sources.yaml` (fontes e afirmações), `diagram.spec.yaml` (spec do diagrama) e `diagram.excalidraw` / `diagram.svg` (gerados).
- `scripts/`: `lint.py`, `build.py`, `excalidraw_gen.py`, `render_diagram.mjs`, `check_seeds.py` e testes.
- `.cursor/`: regras, skills, hooks (`hooks.json`) e o subagente `source-auditor`.

## Comandos

- `make setup`: instala dependências (uv e npm).
- `make build`: regenera glossário, diagramas, README de módulo e tabela do roadmap.
- `make check`: testes, ruff, mypy, `build --check` e lint (deve passar antes de concluir qualquer tarefa).
- `make lint-online`: confere links e trechos citados (antes de `fontes_ok` e `verificado`).
- `make harness-score`: mede a maturidade do harness.
- `make example-pull` (uma vez), `make example-prep PKGS="..."` e `make example F=.cache/examples/x.py`: executam exemplos dos docs só em Docker, com limites de recursos e sem rede (regras em `.cursor/rules/exemplos-seguros.mdc`).

## Fluxo por card (um de cada vez, até o fim)

1. `create-concept-doc`: pesquisa as fontes, escreve `README.md` e `sources.yaml`.
2. `create-excalidraw-diagram`: escreve a spec, gera o diagrama e revisa o PNG em `.cache/`.
3. `update-module-overview`: atualiza o resumo e o diagrama do módulo.
4. `verify-concept`: lint, conferência das fontes (subagente `source-auditor`), checklist e Quiz de 3 perguntas respondido pela IA e gravado no doc (seção Quiz, antes das Referências).

Um pedido de card roda as quatro etapas em sequência, sem pausas. O usuário revisa o Markdown e o diagrama no final e aprova ou pede ajustes; ajustes repetem `make check` e `make lint-online`.

Estado do card: `todo → rascunho → fontes_ok → diagrama_ok → verificado`; nunca pule etapas.

## Convenções

- Definição primeiro, exemplo realista em seguida, depois o mecanismo; texto narrativo e fluido, com um cenário que atravessa o doc.
- Todo termo novo em **negrito**, explicado na primeira aparição e listado na seção Termos Novos do doc; negrito não serve para ênfase.
- Todo fato tem fonte lida nesta sessão, registrada em `sources.yaml` (trechos literais com no máximo ~25 palavras) e citada no texto com `[[n]](URL)`; nada de notas de rodapé `[^n]`.
- Só Markdown portátil (confira a renderização) e nenhum link para arquivo inexistente.
- Cada card entregue tem o diagrama dentro da própria pasta; o diagrama do módulo agrupa os diagramas dos conceitos.
- Python em estilo ruff (aspas simples, linha de até 120) e tipado (mypy).

## Limites (aplicados por hooks em `.cursor/hooks/`)

- Nunca edite à mão arquivos gerados: `GLOSSARY.md`, `diagram.excalidraw`, `diagram.svg`, `docs/<módulo>/diagram.*`. Edite a fonte e rode `make build`.
- Commits, pushes e operações de histórico do git só com pedido explícito do usuário.
- Código de exemplo nunca roda direto no host: só via `make example` (Docker, 256 MB, 1 CPU, sem rede, um por vez).
- Não mexa em arquivos fora do escopo do card em andamento.
