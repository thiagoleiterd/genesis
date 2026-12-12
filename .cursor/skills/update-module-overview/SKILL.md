---
name: update-module-overview
description: Atualiza o README e o diagrama condensado do módulo (docs/<módulo>/) depois que um doc de conceito entra ou muda. Use após create-excalidraw-diagram ou ao pedir "atualizar o módulo".
---

# Atualizar o resumo e o diagrama do módulo

Leia a regra `module-overview`. O diagrama do módulo é o agrupamento dos diagramas de todos os conceitos da pasta, gerado; o trabalho manual é revisar relações e o parágrafo de conexão.

## Passos

1. **Conferir as entradas.** No doc recém-escrito, verifique `resumo_modulo` (1 a 2 frases claras, sem jargão não explicado) e o bloco `modulo:` do `diagram.spec.yaml` (`alimenta`). Revise também os blocos `modulo:` dos docs vizinhos: se o novo conceito altera dependências (por exemplo, passa a alimentar outro card), ajuste o `alimenta` do doc correto.

2. **Regenerar.** `make build` atualiza a tabela do README do módulo, o diagrama condensado (spec, `.excalidraw`, `.svg`) e a tabela do `ROADMAP.md`.

3. **Olhar o diagrama do módulo.** Abra `.cache/docs__<módulo>__diagram.png`: o conceito novo aparece em sua moldura com todos os nós e setas do próprio diagrama, os pendentes como molduras cinza tracejadas, e as setas entre molduras fazem sentido. Se houver cruzamentos confusos, remova setas pouco relevantes do `alimenta` (a relação continua descrita no texto). Se faltar algo, a correção é no diagrama do conceito, nunca no do módulo.

4. **Revisar "Como os conceitos se conectam"** no README do módulo (fora do bloco automático). Com 2 ou mais conceitos escritos, escreva um parágrafo curto que diga como eles se encadeiam e que problema do módulo cada um resolve; mencione relações com outros módulos aqui, não no diagrama. Com 1 conceito, mantenha o marcador de que falta conteúdo.

5. **Validar.** `make build-check` e `make lint` sem erros.

## Checklist de saída

- [ ] `resumo_modulo` do novo doc revisado.
- [ ] Diagrama do módulo regenerado, com todos os nós de cada conceito, e conferido visualmente.
- [ ] Parágrafo de conexão atualizado (quando houver 2 ou mais conceitos).
- [ ] `make build-check` limpo.

Siga direto para a skill `verify-concept`, sem parar.
