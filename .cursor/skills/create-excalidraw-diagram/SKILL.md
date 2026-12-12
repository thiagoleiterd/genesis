---
name: create-excalidraw-diagram
description: Cria e valida o diagrama Excalidraw de um conceito do Genesis a partir de uma spec (diagram.spec.yaml), renderiza e revisa visualmente. Use depois que o doc do card está em fontes_ok, ou ao pedir "criar o diagrama de <card>".
---

# Criar o diagrama de um conceito

Base: a skill `arch-maps` do ganeko-skills (script → render → olhar cada imagem). Leia a regra `diagram-excalidraw` antes.

## Passos

1. **Inventário.** Leia o README do doc. Liste o mecanismo que o texto explica: entradas, etapas que transformam, quem decide ou limita, saídas, e o risco ou custo. Confira que `etapas_criticas` do front matter cobre todas as críticas (ajuste o front matter se faltar alguma). Pronto quando cada etapa crítica tem um nó previsto e o desenho contaria a história do doc sozinho (use os mesmos nomes do texto).

2. **Escrever `docs/<módulo>/<card>/diagram.spec.yaml`.**
   - Nós com `id`, `rotulo` curto e `tipo` pela paleta; setas em `arestas` com rótulo curto dizendo o que acontece ("divide em", "consulta"). Não entregue só uma grade de caixas com nomes: sem entradas, saídas, decisões e riscos o diagrama não explica nada.
   - Fluxo principal da esquerda para a direita; riscos, custos e alternativas na linha de baixo. Nós ligados em células adjacentes.
   - Máximo de 12 nós. Se passar, simplifique ou divida.
   - Bloco `modulo:` com `alimenta` (slugs do mesmo módulo que dependem deste card). Este diagrama será copiado por inteiro para o diagrama do módulo.

3. **Gerar e renderizar.** `make build` cria `diagram.excalidraw` e `diagram.svg` e salva o PNG de revisão em `.cache/`. Erro de spec (tipo inválido, posição ocupada, nó inexistente) é impresso; corrija a spec.

4. **Olhar a imagem.** Abra `.cache/docs__<módulo>__<card>__diagram.png` com a ferramenta de leitura de imagens e confira:
   - todos os rótulos legíveis e sem corte;
   - nenhuma seta cruzando nó ou texto; pontas de seta visíveis;
   - todas as etapas críticas presentes e na ordem certa;
   - a história do doc é contável só olhando o desenho (mecanismo, não lista de nomes).
   Se falhar, edite a spec (reposicione com `linha`/`coluna`, encurte rótulos) e volte ao passo 3. Pronto quando a imagem passar em todos os itens.

5. **Integrar no doc.** Na seção Diagrama do README (troque o `_Diagrama pendente._`): `![descrição](diagram.svg)`, link `[Abrir no Excalidraw](diagram.excalidraw)` e uma frase por etapa crítica. Altere `status` para `diagrama_ok`.

6. **Validar.** `make build` e `make lint` sem erros (o lint confere o JSON, os bindings das setas, as etapas críticas e se o SVG está em dia).

## Checklist de saída

- [ ] `diagram.spec.yaml`, `.excalidraw` e `.svg` existem **na pasta do card**; nada editado à mão nos gerados.
- [ ] PNG aberto e aprovado visualmente.
- [ ] Todas as `etapas_criticas` são rótulos de nó.
- [ ] README referencia o SVG e linka o `.excalidraw`.
- [ ] `status: diagrama_ok` e `make lint` limpo.

Siga direto para a skill `update-module-overview`, sem parar: o diagrama é revisado pelo usuário no final do fluxo, junto com o texto.
