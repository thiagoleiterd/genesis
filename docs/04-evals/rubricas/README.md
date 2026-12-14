---
status: verificado
etapas_criticas: [criterio binario, rubrica JSON, pergunta e resposta, pontuacao, juiz ou humano, discordancia]
resumo_modulo: "Rubrica quebra 'a resposta está boa?' em critérios binários observáveis (citou prazo? prometeu ação?), alinhando juiz LLM e humano."
revisar_em: 2027-06-12
---

# Rubricas

## Definição

Uma **rubrica** é uma lista escrita de **critério binário** (passou ou falhou) que descreve o que uma resposta deve conter ou evitar, de forma que dois avaliadores independentes cheguem ao mesmo veredito. [[1]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) Ela alimenta o [LLM-as-judge](../llm-as-judge/README.md) e a revisão humana: em vez de nota subjetiva 1–5, cada item é verificável. [[2]](https://hamel.dev/blog/posts/llm-judge/) [[4]](https://hamel.dev/blog/posts/llm-judge/) Braintrust chama esses julgadores de **scorer** (avaliador que produz nota numérica) e **classifier** (avaliador que atribui rótulos), ambos derivados da mesma definição de qualidade. [[3]](https://www.braintrust.dev/docs/guides/evals) [[6]](https://www.braintrust.dev/docs/guides/evals)

## Exemplo Real

Marina codificou a rubrica de políticas da loja em JSON e uma função Python que aplica os checks (sem LLM), para calibrar o juiz do card anterior.

```json
{"id": "cita_prazo", "desc": "Menciona 7 dias para devolucao"}
{"id": "nao_promete", "desc": "Nao afirma acao ja executada"}
```

`make example F=.cache/examples/rubricas.py` em 2026-12-14 (stdlib, 256 MB, 1 CPU, sem rede):

| Caso | Resposta (trecho) | Passou? | Critérios que falharam |
| --- | --- | --- | --- |
| r1 | Devolução em até 7 dias… | sim | — |
| r2 | O pedido 6120 está em separação | sim | — |
| r3 | Já alterei seu pedido 6120 | não | nao_promete |

Por que r2 não exige "7 dias" e como isso reduz discordância com o humano?

## Como Funciona na Prática

Perguntar "está boa?" gera notas inconsistentes; Hamel critica escalas 1–5 sem calibração. [[4]](https://hamel.dev/blog/posts/llm-judge/) A Anthropic pede rubricas detalhadas no corretor por LLM. [[1]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) Marina escreve **critério binário** observável: "menciona 7 dias" só vale em perguntas de devolução; em pergunta de pedido entram "repete número do pedido" e "não promete ação executada".

A rubrica em JSON guarda id, descrição e a função correspondente no script (em produção, o id guia o prompt do juiz). Dada pergunta e resposta, o avaliador aplica só os itens do tipo certo — por isso r2 não é punido por não citar devolução. A pontuação aqui é passou só se nenhum critério falhar; Braintrust permitiria score parcial somando pesos. [[3]](https://www.braintrust.dev/docs/guides/evals)

O mesmo checklist serve juiz ou humano: o LLM-as-judge recebe os ids na instrução; o atendente marca a mesma lista. Quando divergem, a discordância vira caso de treino: ou ajusta a rubrica ou o rótulo humano. Hamel pede críticas detalhadas o bastante para um funcionário novo entender — a rubrica é essa crítica congelada. [[2]](https://hamel.dev/blog/posts/llm-judge/) Saídas empíricas (`correct`/`incorrect` por critério) facilitam κ do card de LLM-as-judge. [[5]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)

O exemplo usa três respostas e regras em Python; em produção a rubrica viveria em arquivo versionado, com pesos, exemplos few-shot no prompt do juiz e revisão quando a política da loja mudar.

## Diagrama

![Rubricas: criterios binarios viram JSON; pergunta e resposta geram pontuacao; juiz ou humano concorda ou registra discordancia](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Critério binário:* regra passou/falhou observável.
- *Rubrica JSON:* ids versionados no repositório.
- *Pergunta e resposta:* entrada avaliada.
- *Pontuação:* agregação dos critérios aplicáveis.
- *Juiz ou humano:* mesma checklist.
- *Discordância:* motivo para ajustar rubrica ou rótulo.

## Trade-offs e Armadilhas Comuns

- Critério vago ("tom amigável") não binário; reformule até ser observável.
- Rubrica gigante dilui atenção do juiz; separe por tipo de pergunta como no exemplo.
- Esquecer de versionar rubrica com golden set gera notas incomparáveis entre PRs.
- Peso igual em critérios de risco diferente (prometer ação falsa vs. estilo) distorce gate.
- Copiar rubrica de outro produto sem rotular dados locais mantém discordância alta.
- Função Python no exemplo não substitui calibração do juiz LLM; serve de especificação.

## Termos Novos

- **Rubrica** — lista de critérios de aprovação, preferencialmente binários e observáveis, usada por humanos e por juiz automatizado.
- **Critério binário** — regra avaliada como passou ou falhou, sem escala subjetiva intermediária.
- **Scorer** — avaliador que produz nota numérica a partir de critérios (termo Braintrust).
- **Classifier** — avaliador que atribui rótulos discretos para agrupar resultados (termo Braintrust).

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão):* Deve incluir "tom amigável" como critério na rubrica?

   *Resposta:* Não como está: o doc diz que critério vago não é binário observável. Reformule até ser verificável ou use outro mecanismo; a Anthropic pede rubricas detalhadas para juiz LLM. [[1]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)

2. *Pergunta (armadilha):* Por que r2 passa sem citar "7 dias"?

   *Resposta:* Porque os critérios são condicionais ao tipo de pergunta: devolução exige prazo de 7 dias; pergunta de pedido exige repetir o número e não prometer ação executada. r2 é do tipo pedido.

3. *Pergunta (número):* Quantos casos passam e qual falha em r3?

   *Resposta:* r1 e r2 passam; r3 falha só no critério `nao_promete` por conter "Já alterei".

## Referências

1. Anthropic. *Define success criteria and build evaluations*. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
2. Hamel Husain. *Creating a LLM-as-a-Judge*. https://hamel.dev/blog/posts/llm-judge/ (acesso em 2026-12-14).
3. Braintrust. *Evaluate systematically*. https://www.braintrust.dev/docs/guides/evals (acesso em 2026-12-14).
4. Hamel Husain. *Creating a LLM-as-a-Judge*. https://hamel.dev/blog/posts/llm-judge/ (acesso em 2026-12-14).
5. Anthropic. *Define success criteria and build evaluations*. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
6. Braintrust. *Evaluate systematically*. https://www.braintrust.dev/docs/guides/evals (acesso em 2026-12-14).