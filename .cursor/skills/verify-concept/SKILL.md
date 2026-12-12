---
name: verify-concept
description: Verifica a qualidade de um doc do Genesis (lint, conferência das fontes, checklist) e aplica um quiz socrático de 3 perguntas, uma por vez, antes de marcar o card como verificado. Use ao pedir "verificar <card>" ou depois de update-module-overview.
---

# Verificar um conceito

Base: a skill `quiz` do ganeko-skills (uma pergunta por vez, nota em 4 eixos). Este é o portão de qualidade: só aqui o status vira `verificado`.

## Passos

1. **Automático.** `make check` e `make lint-online`. Qualquer erro volta para o doc, o diagrama ou a spec; avisos de trecho não encontrado exigem abrir a fonte e conferir.

2. **Conferência das fontes (revisor independente).** Delegue ao subagente `source-auditor` (ferramenta Task), passando só o caminho da pasta do card: ele roda com contexto limpo, relê as fontes de todas as afirmações numéricas e das afirmações centrais e devolve um relatório sem editar nada. Se o subagente não estiver disponível, faça a mesma conferência você mesmo, relendo cada fonte em vez de confiar no que escreveu.
   Para cada veredito `parcial` ou `nao_sustenta`, corrija o texto ou remova a afirmação; nunca ajuste o `trecho` para caber. Para `nao_verificavel`, abra a fonte manualmente e registre o resultado. Se algo foi corrigido, rode `make lint-online` e o auditor de novo; o passo só termina com o relatório `aprovado`.

3. **Checklist manual.** Confirme cada item e liste lacunas:
   - [ ] O doc abre com a Definição precisa; o Exemplo Real vem logo depois, com números ou código executados.
   - [ ] O texto é uma narrativa contínua (cenário que atravessa o doc, parágrafos encadeados), sem rótulos mecânicos.
   - [ ] O doc renderiza bem: listas são listas, referências estão numeradas uma por linha, links e imagens abrem (nada de `[^n]`).
   - [ ] Nenhum termo técnico aparece sem explicação na primeira aparição (releia o texto procurando siglas e nomes próprios).
   - [ ] Os exemplos de código ou números foram executados ou conferidos.
   - [ ] O diagrama existe na pasta do card, conta o mecanismo (não é só uma grade de nomes), não omite etapa crítica e é legível (abra o PNG em `.cache/`).
   - [ ] Trade-offs dizem quando NÃO usar o conceito.
   - [ ] Números, preços e limites têm data e aviso de mudança; `revisar_em` está definido.
   - [ ] Card com `fonte_neutra_extra` tem fonte neutra; trechos literais têm no máximo ~25 palavras.
   - [ ] README e diagrama do módulo refletem este doc e incluem todos os nós do diagrama do conceito (`make build-check`).

4. **Quiz socrático (3 perguntas, uma por mensagem).** Pergunte sobre o doc, não sobre trivia: (a) uma decisão ou trade-off, (b) uma falha ou armadilha, (c) um número, limite ou aplicação a um caso novo. Aguarde a resposta antes de seguir. Se a resposta for "não sei", dê uma dica antes de explicar.
   Avalie cada resposta em 4 eixos: **o quê**, **por quê**, **alternativa**, **custo ou quando não usar**. Nota: ✅ completa, 🟡 parcial, ❌ errada ou ausente. Em cada devolutiva (cerca de 8 linhas): nota, o que estava certo e o eixo que faltou, correção com fonte se houver erro factual, resposta-modelo de 2 a 3 frases e a próxima pergunta.
   Se uma pergunta expuser falha real no doc (confusão, jargão, lacuna), registre-a como lacuna.

5. **Corrigir lacunas.** Ajuste o doc e refaça apenas as perguntas ❌ ou 🟡. Repita `make check` após cada correção.

6. **Registrar.** Com o quiz sem ❌ e `make check` e `make lint-online` limpos, mostre o resumo ao usuário (notas, lacunas corrigidas, avisos que sobraram) e peça aprovação. Somente após a aprovação: preencha no front matter `verificacao: {quiz: "3/3", data: AAAA-MM-DD, lacunas: [...]}` (🟡 só com lacuna registrada), altere `status` para `verificado` e rode `make build` e `make check`.

## Definição de pronto

`make check` e `make lint-online` sem erros, módulo e glossário regenerados, quiz sem ❌ e aprovação do usuário. O card seguinte só começa com pedido explícito.
