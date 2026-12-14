---
name: verify-concept
description: Verifica a qualidade de um doc do Genesis (lint, conferência das fontes, checklist), faz o quiz de 3 perguntas respondido pela IA e o grava na seção Quiz do doc, e marca o card como verificado. Use ao pedir "verificar <card>" ou como última etapa do fluxo do card, depois de update-module-overview.
---

# Verificar um conceito

Este é o portão de qualidade: só aqui o status vira `verificado`. Roda sem pausas, dentro do fluxo do card; o usuário revisa o resultado no final.

## Passos

1. **Automático.** `make check` e `make lint-online`. Qualquer erro volta para o doc, o diagrama ou a spec; avisos de trecho não encontrado exigem abrir a fonte e conferir.

2. **Conferência das fontes (revisor independente).** Delegue ao subagente `source-auditor` (ferramenta Task), passando só o caminho da pasta do card: ele roda com contexto limpo, relê as fontes de todas as afirmações numéricas e das afirmações centrais e devolve um relatório sem editar nada. Se o subagente não estiver disponível, faça a mesma conferência você mesmo, relendo cada fonte em vez de confiar no que escreveu.
   Para cada veredito `parcial` ou `nao_sustenta`, corrija o texto ou remova a afirmação; nunca ajuste o `trecho` para caber. Para `nao_verificavel`, abra a fonte manualmente. Se algo foi corrigido, rode `make lint-online` e o auditor de novo (basta nas afirmações alteradas); o passo só termina com o relatório `aprovado`.

3. **Checklist manual.** Confirme cada item e corrija as lacunas:
   - [ ] O doc abre com a Definição precisa; o Exemplo Real vem logo depois, com números ou código executados.
   - [ ] O texto é uma narrativa contínua (cenário que atravessa o doc, parágrafos encadeados), sem rótulos mecânicos.
   - [ ] O doc renderiza bem: listas são listas, referências estão numeradas uma por linha, links e imagens abrem (nada de `[^n]`).
   - [ ] Nenhum termo técnico aparece sem explicação na primeira aparição (releia procurando siglas e nomes próprios).
   - [ ] Os exemplos de código ou números foram executados ou conferidos.
   - [ ] Os exemplos rodaram pelo runner (`make example`), dentro dos limites, sem rede (ou com a justificativa aprovada), sem modelo local nem pacote fora da allowlist, e o doc declara o que foi simplificado e o que mudaria em produção.
   - [ ] Nenhum container do laboratório ficou ativo (`docker ps -a --filter label=genesis-example` vazio).
   - [ ] O diagrama existe na pasta do card, conta o mecanismo (não é só uma grade de nomes), não omite etapa crítica e é legível (abra o PNG em `.cache/`).
   - [ ] Trade-offs dizem quando NÃO usar o conceito.
   - [ ] Números, preços e limites têm data e aviso de mudança; `revisar_em` está definido.
   - [ ] Card com `fonte_neutra_extra` tem fonte neutra; trechos literais têm no máximo ~25 palavras.
   - [ ] README e diagrama do módulo refletem este doc e incluem todos os nós do diagrama do conceito (`make build-check`).

4. **Quiz respondido pela IA (3 perguntas).** Escreva três perguntas sobre o doc, retomando o cenário dele e sem trivia: (a) uma decisão ou trade-off, (b) uma falha ou armadilha, (c) um número, limite ou aplicação a um caso novo (com os números do próprio doc).
   - Delegue as respostas a um subagente (`generalPurpose`) com contexto limpo. No prompt, dê só o caminho do `README.md` do card e as perguntas; proíba ler outros arquivos, pesquisar na web, editar ou rodar comandos; peça respostas em pt-BR de 3 a 6 frases, usando só o que o doc diz, cobrindo o que fazer, por quê, a alternativa e o custo ou quando não usar, e dizendo "o documento não diz" quando faltar informação.
   - Compare cada resposta com o doc. Resposta errada, vaga ou com "o documento não diz" para algo que o leitor precisa saber é lacuna do doc: corrija o texto (com fonte, se for fato) e repita a pergunta no subagente. Lacunas que só sinalizam um detalhe fora do escopo do doc podem ficar.
   - Grave na seção `## Quiz` (substituindo `_Quiz pendente._`) as três perguntas e as respostas finais, no formato de `doc-template`: itens `1. *Pergunta (tipo):* ...` e, indentada, `*Resposta:* ...`. Reescreva as respostas na voz do doc e sem pedir desculpas ("o documento não diz" não entra), com os mesmos marcadores `[[n]](URL)` dos fatos de fonte, sem negrito e sem ids novos.

5. **Fechar.** Altere `status` para `verificado`, rode `make build`, `make check` e `make lint-online` (devem passar sem erros nem avisos) e entregue ao usuário: o que foi corrigido na auditoria e no quiz, avisos que sobraram, o caminho do `README.md` e do `diagram.svg`/`diagram.excalidraw` para revisão do Markdown e do diagrama. O usuário aprova ou pede ajustes; ajustes repetem `make build`, `make check` e `make lint-online` (e o auditor, se mexer em afirmações ou fontes).

## Definição de pronto

`make check` e `make lint-online` sem erros, módulo e glossário regenerados, auditoria das fontes `aprovada` e seção Quiz com as três perguntas respondidas. O card seguinte só começa com pedido explícito.
