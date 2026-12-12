---
name: create-concept-doc
description: Escreve o doc de UM card do roadmap do Genesis (docs/<módulo>/<card>/README.md + sources.yaml), partindo de um problema real, com fontes lidas e rastreadas, e atualiza o glossário. Use ao pedir "criar o doc de <card>", "próximo card" ou "escrever o conceito X".
---

# Criar o doc de um conceito

Um card por execução. Base: a skill `lesson` do repositório YudiG12/ganeko-skills (problema real → o que quebra → por quê → nome técnico → solução), com rastreio de fontes. Leia antes as regras `genesis-core`, `doc-template` e `sources-auditaveis`.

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

3. **Escolher o exemplo concreto** que conduz o doc (números reais, pseudocódigo ou código curto). Se for código, execute-o para confirmar a saída antes de publicar (por exemplo, `uv run python` ou `node`); registre valores obtidos, não inventados.

4. **Escrever `sources.yaml`** (formato em `sources-auditaveis`) e o `README.md` do doc em `docs/<módulo>/<card>/`, status `rascunho`.
   - Siga exatamente o template de `doc-template` (6 seções).
   - Escada em "Como Funciona na Prática": cenário real → o que quebra → por que quebra → nome técnico → como se resolve, dizendo qual parte do problema cada solução remove.
   - Termos novos em **negrito** na primeira aparição, definidos na mesma frase, e listados em `termos_novos` (front matter) e na seção Termos Novos. Se o termo já pertence a um pré-requisito, faça link para o doc dele em vez de redefinir (o glossário não aceita definição duplicada).
   - Toda afirmação factual com `[^n]`; números e limites com data e aviso de que podem mudar.
   - Defina `etapas_criticas` (as etapas do fluxo que o diagrama não pode omitir) e `resumo_modulo`.

5. **Validar.**
   - `make build` (gera glossário, módulo e tabela do roadmap) e `make lint`; corrija até zerar os erros.
   - `make lint-online`; avisos de página dinâmica ou bloqueada exigem conferência manual do trecho na fonte.
   - Com tudo limpo, altere `status` para `fontes_ok` e rode `make build` de novo.

6. **Entregar.** Mostre ao usuário: card, fontes usadas (nível e o que sustentam), termos novos e pendências. Próximo passo: skill `create-excalidraw-diagram`. Não avance sozinho para o diagrama.

## Checklist de saída

- [ ] Problema real com exemplo concreto antes de qualquer definição formal.
- [ ] Todo termo novo explicado na primeira aparição; nenhum negrito fora de termos.
- [ ] Toda afirmação não óbvia tem `[^n]` com localizador e trecho.
- [ ] Mínimo de 2 fontes, 1 de Nível 1; fonte neutra quando exigida.
- [ ] `make lint` e `make lint-online` sem erros.
