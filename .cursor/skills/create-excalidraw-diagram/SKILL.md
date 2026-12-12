---
name: create-excalidraw-diagram
description: Cria e valida o diagrama Excalidraw de um conceito do Genesis a partir de uma spec (diagram.spec.yaml), renderiza e revisa visualmente. Use depois que o doc do card está em fontes_ok, ou ao pedir "criar o diagrama de <card>".
---

# Criar o diagrama de um conceito

Base: a skill `arch-maps` do ganeko-skills (script → render → olhar cada imagem). Leia a regra `diagram-excalidraw` antes.

## Passos

1. **Inventário.** Leia o README do doc. Liste as etapas do fluxo de dados ou de decisão que o conceito explica; confira que `etapas_criticas` do front matter cobre todas as críticas (ajuste o front matter se faltar alguma). Pronto quando cada etapa crítica tem um nó previsto.

2. **Escrever `docs/<módulo>/<card>/diagram.spec.yaml`.**
   - Nós com `id`, `rotulo` curto e `tipo` pela paleta; setas em `arestas` (rótulo só quando necessário).
   - Fluxo principal da esquerda para a direita; riscos, custos e alternativas na linha de baixo. Nós ligados em células adjacentes.
   - Máximo de 12 nós. Se passar, simplifique ou divida.
   - Bloco `modulo:` com `rotulo`, `tipo` e `alimenta` (slugs do mesmo módulo que dependem deste card).

3. **Gerar e renderizar.** `make build` cria `diagram.excalidraw` e `diagram.svg` e salva o PNG de revisão em `.cache/`. Erro de spec (tipo inválido, posição ocupada, nó inexistente) é impresso; corrija a spec.

4. **Olhar a imagem.** Abra `.cache/docs__<módulo>__<card>__diagram.png` com a ferramenta de leitura de imagens e confira:
   - todos os rótulos legíveis e sem corte;
   - nenhuma seta cruzando nó ou texto; pontas de seta visíveis;
   - todas as etapas críticas presentes e na ordem certa;
   - a história do doc é contável só olhando o desenho.
   Se falhar, edite a spec (reposicione com `linha`/`coluna`, encurte rótulos) e volte ao passo 3. Pronto quando a imagem passar em todos os itens.

5. **Integrar no doc.** Na seção Diagrama do README: `![descrição](diagram.svg)`, link `[Abrir no Excalidraw](diagram.excalidraw)` e uma frase por etapa crítica. Altere `status` para `diagrama_ok`.

6. **Validar.** `make build` e `make lint` sem erros (o lint confere o JSON, os bindings das setas, as etapas críticas e se o SVG está em dia).

## Checklist de saída

- [ ] `diagram.spec.yaml`, `.excalidraw` e `.svg` existem; nada editado à mão nos gerados.
- [ ] PNG aberto e aprovado visualmente.
- [ ] Todas as `etapas_criticas` são rótulos de nó.
- [ ] README referencia o SVG e linka o `.excalidraw`.
- [ ] `status: diagrama_ok` e `make lint` limpo.

Próximo passo: skill `update-module-overview`.
