---
name: create-concept-doc
description: Escreve o doc de UM card do roadmap do Genesis (docs/<módulo>/<card>/README.md + sources.yaml), partindo de um problema real, com fontes lidas e rastreadas, e atualiza o glossário. Use ao pedir "criar o doc de <card>", "próximo card" ou "escrever o conceito X".
---

# Criar o doc de um conceito

Um card por execução. Base: a skill `lesson` do repositório YudiG12/ganeko-skills, adaptada: definição → exemplo realista → mecanismo contado como narrativa, com rastreio de fontes. Leia antes as regras `genesis-core`, `doc-template` e `sources-auditaveis`.

## Passos

1. **Escolher o card.**
   - Use o card pedido; sem pedido, o primeiro `a fazer` da tabela do `ROADMAP.md`, na ordem de release, cujos pré-requisitos já têm doc (status `rascunho` ou superior). Anuncie o card e seus pré-requisitos. O card só poderá ser `verificado` depois que seus pré-requisitos também forem.
   - Leia o card em `scripts/data/roadmap.yaml` e as fontes-semente em `scripts/data/roadmap-seeds.json` (saúde em `seeds-health.json`).
   - Pronto quando houver um único card escolhido.

2. **Pesquisar e ler as fontes (antes de escrever).**
   - Leia com WebFetch cada fonte-semente utilizável (`ok` ou `redirect`; use a URL final). Vídeo, bloqueada ou paga: use só como complemento e procure equivalente textual.
   - Busque pelo menos 1 fonte de Nível 1 (documentação oficial, especificação, paper, livro). Se o card tem `fonte_neutra_extra: true`, inclua 1 fonte neutra.
   - Para cada fato que irá ao texto, anote fonte, localizador e um trecho de até 25 palavras. Se a fonte não sustentar o fato, não use.
   - Pronto quando há pelo menos 2 fontes lidas (1 de Nível 1) e a lista de fatos com localizador.

3. **Escolher o cenário e o exemplo** que conduzem o doc: uma situação próxima do dia a dia de quem constrói sistemas, com um personagem ou sistema concreto que reaparece até o fim. Todo número ou código do exemplo é executado antes de publicar, **só pelo runner em Docker** (regra `exemplos-seguros`; nunca `uv run --with`, `pip install` nem `python` no host, que o hook bloqueia). Fluxo:
   - Escreva o script em `.cache/examples/<card>.py`: dados sintéticos pequenos, sem modelos locais, com teto de iterações e de chamadas.
   - Apresente a ficha de 5 linhas no chat (conceito, dependências, rede, RAM e CPU estimadas, risco). Se passar dos limites (256 MB, 1 CPU, 60 s, sem rede), proponha antes uma alternativa mais leve.
   - Dependências da allowlist: `make example-prep PKGS="..."` (só se faltar; pede aprovação). Se faltar a imagem, `make example-pull` (pede aprovação).
   - Execute com `make example F=.cache/examples/<card>.py` e registre ferramenta, versão, limites usados e valores obtidos, nunca inventados. O doc diz o que foi simplificado (dados sintéticos, em memória, mock) e o que mudaria em produção.
   - Pronto quando o exemplo roda dentro dos limites e deixa uma pergunta que o mecanismo responde.

4. **Escrever `sources.yaml`** (formato em `sources-auditaveis`) e o `README.md` do doc em `docs/<módulo>/<card>/`, status `rascunho`.
   - Siga exatamente o template de `doc-template` (8 seções) e o estilo de escrita dele.
   - Abra com **Definição** (precisa, curta, com o termo em negrito) e só depois o **Exemplo Real**. Em "Como Funciona na Prática", conte o mecanismo retomando o cenário: o que se tentou, onde falhou (com valores), por que falhou, o nome técnico da solução e que parte do problema ela remove. Texto corrido e encadeado, sem rótulos mecânicos.
   - Termos novos em **negrito** na primeira aparição, definidos na mesma frase, e listados na seção Termos Novos (que alimenta o glossário). Se o termo já pertence a um pré-requisito, faça link para o doc dele em vez de redefinir (o glossário não aceita definição duplicada).
   - Toda afirmação factual com o marcador `[[n]](URL da fonte)` (nunca `[^n]`); Referências como lista numerada, um item por linha; números e limites com data e aviso de que podem mudar.
   - Antes do diagrama existir, a seção Diagrama diz só `_Diagrama pendente._` (nada de link para arquivo inexistente). Antes da verificação, a seção Quiz diz só `_Quiz pendente._`.
   - Defina `etapas_criticas` (as etapas do fluxo que o diagrama não pode omitir) e `resumo_modulo`.

5. **Validar.**
   - Releia o doc renderizado (ou confira a estrutura Markdown): listas viram listas, links funcionam, o texto lê como história contínua.
   - `make build` (gera glossário, módulo e tabela do roadmap) e `make lint`; corrija até zerar os erros.
   - Altere `status` para `fontes_ok` e rode `make lint-online`: o lint online só confere os trechos citados a partir desse estado (em `rascunho` ele passa sem testar nada). Avisos de trecho não encontrado vêm de página dinâmica (use a versão estática, por exemplo `arxiv.org/html/<id>` em vez de `/abs`), de crases ou símbolos no trecho (use um trecho em texto simples) ou de trecho mal copiado; confira manualmente na fonte e corrija até zerar.
   - Rode `make build` de novo.

6. **Seguir.** Siga direto para a skill `create-excalidraw-diagram`, sem parar: o pedido de um card cobre o fluxo inteiro, e o relatório ao usuário (card, fontes e o que sustentam, termos novos, pendências) sai no final de `verify-concept`.

## Checklist de saída

- [ ] Abre com a definição precisa; o exemplo realista vem logo depois, com números ou código executados via `make example` (Docker, dentro dos limites), com as simplificações declaradas.
- [ ] Todo termo novo explicado na primeira aparição; nenhum negrito fora de termos.
- [ ] Toda afirmação não óbvia tem `[[n]](URL)` com localizador e trecho; Referências é lista numerada.
- [ ] Texto narrativo: um cenário atravessa o doc, sem rótulos mecânicos nem blocos de itens soltos onde cabe um parágrafo.
- [ ] Nenhum link ou imagem para arquivo inexistente.
- [ ] Mínimo de 2 fontes, 1 de Nível 1; fonte neutra quando exigida.
- [ ] `make lint` e `make lint-online` sem erros.
