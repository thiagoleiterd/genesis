---
status: verificado
etapas_criticas: [pull request, filtro de paths, rodar golden set, comparar metrica, gate falha, comentario no PR]
resumo_modulo: "Evals no CI rodam o golden set (e métricas associadas) em cada PR que mexe em prompt, modelo ou busca, e bloqueiam merge se a taxa cair abaixo do baseline."
revisar_em: 2027-06-12
---

# Evals no CI

## Definição

**Evals no CI** são o passo de integração contínua em que o pipeline do repositório executa o [golden set](../golden-set/README.md) (e corretores associados, como [LLM-as-judge](../llm-as-judge/README.md)) em cada pull request que toca arquivos de prompt, modelo ou recuperação. Um **gate** (regra que falha o job) interrompe o merge quando a taxa fica abaixo do **baseline** (referência da versão aceita). [[1]](https://www.braintrust.dev/docs/guides/evals) Hamel Husain descreve o hábito de rodar evals de nível 1 a cada mudança de código. [[2]](https://hamel.dev/blog/posts/evals/) Ferramentas como Promptfoo publicam uma GitHub Action que reexecuta a avaliação quando arquivos monitorados mudam e posta o resultado no PR. [[3]](https://www.promptfoo.dev/docs/integrations/github-action/)

## Exemplo Real

Marina (ilustrativo) fixou baseline 0,6875 (11/16 no golden set da versão 2 do card de golden set). No CI simulado, cada PR roda os mesmos 16 casos; o gate exige taxa ≥ baseline − 0,05 (0,6375).

`make example F=.cache/examples/evals-no-ci.py` em 2026-12-14 (Python 3.11, 256 MB, 1 CPU, sem rede):

| Rodada simulada | Aprovados | Taxa | Passou no gate? |
| --- | --- | --- | --- |
| pr_melhor_busca | 12/16 | 0,75 | sim |
| pr_piorem_prompt | 9/16 | 0,5625 | não |

O JSON lista `ci_bloquearia_pr: ["pr_piorem_prompt"]` e imprime no stderr que o workflow falharia — sem `exit 1` no runner de exemplos. Por que filtrar paths e como publicar o resultado para o revisor?

## Como Funciona na Prática

Eval manual some na correria. O ciclo que Braintrust descreve coloca automação no CI/CD para pegar regressões antes da produção. [[1]](https://www.braintrust.dev/docs/guides/evals) Offline, os mesmos dados produzem resultados reprodutíveis e comparáveis no tempo. [[6]](https://www.braintrust.dev/docs/guides/evals) Marina amarra isso ao golden set versionado: o commit do PR dispara o job, não um notebook esquecido.

Um workflow típico começa no pull request. O gatilho usa **filtro de paths** (lista de arquivos que disparam o job) — por exemplo `prompts/**` no exemplo da Promptfoo — para não gastar minutos quando só mudou README. [[4]](https://www.promptfoo.dev/docs/integrations/github-action/) No repositório dela, paths incluiriam `golden.jsonl`, prompts do agente e config de embedding. O job roda o golden set com o mesmo corretor do ambiente local (aqui substituído por contagens fictícias). Em seguida compara a métrica: taxa de aprovação ou [métricas de retrieval](../metricas-de-retrieval/README.md) se o PR mexe na busca. O gate falha e interrompe o merge quando a taxa fica abaixo do mínimo; no exemplo, 0,5625 < 0,6375. Um comentário no PR entrega link ou resumo — a action da Promptfoo posta automaticamente no pull request. [[5]](https://www.promptfoo.dev/docs/integrations/github-action/)

Os evaluators (corretores e scorers da Braintrust) são os mesmos do ambiente local; o CI só orquestra. [[7]](https://www.braintrust.dev/docs/guides/evals) Hamel lembra que o conjunto deve crescer com falhas novas, então o pipeline deve usar a versão commitada do golden set, não um arquivo solto na máquina do dev. [[8]](https://hamel.dev/blog/posts/evals/)

O exemplo não roda GitHub Actions de verdade: simula duas rodadas e o gate em Python. Em produção viriam workflow YAML, segredos de API se o eval chamar modelo, cache de avaliações (Promptfoo cacheia requisições LLM) e tempo de job compatível com o tamanho do conjunto. Evals pesados podem rodar em nightly e evals leves em cada PR — o doc não prescreve frequência além das fontes acima.

## Diagrama

![Evals no CI: PR passa por filtro de paths, roda golden set, compara metrica; gate falha ou libera merge; comentario no PR](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Pull request:* gatilho do workflow.
- *Filtro de paths:* decide se eval roda.
- *Rodar golden set:* mesmos casos e corretores do ambiente local.
- *Comparar metrica:* taxa vs baseline.
- *Gate falha:* bloqueia merge se abaixo do mínimo.
- *Comentario no PR:* link ou resumo para o revisor.

## Trade-offs e Armadilhas Comuns

- Rodar eval só na main deixa regressão chegar ao merge; o valor está no PR. [[1]](https://www.braintrust.dev/docs/guides/evals)
- Sem filtro de paths, CI fica lento e caro; com filtro errado, mudança crítica passa sem eval.
- Baseline desatualizado bloqueia PR bom ou libera PR ruim; versionar golden set e baseline juntos.
- Gate só na média esconde troca de casos (ver golden set); leia falhas individuais.
- Postar só "falhou" sem link frustra revisor; copie padrão de comentário automático. [[5]](https://www.promptfoo.dev/docs/integrations/github-action/)
- Simulação usa taxas inventadas; números reais dependem do agente e do conjunto de Marina.

## Termos Novos

- **Evals no CI** — execução automatizada do golden set e corretores no pipeline de integração contínua, usualmente em pull requests.
- **Gate** — regra que falha o pipeline quando a métrica fica abaixo do limite acordado.
- **Baseline** — taxa ou score de referência (por exemplo a versão em produção) contra a qual o PR é comparado.
- **Filtro de paths** — configuração do CI que limita em quais arquivos alterados o job de eval dispara.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão):* `pr_melhor_busca` tem taxa 0,75 e `pr_piorem_prompt` 0,5625 com baseline 0,6875 e tolerância 0,05. Qual PR o gate libera?

   *Resposta:* Só `pr_melhor_busca`. O mínimo é 0,6375 (0,6875 − 0,05). 0,75 passa; 0,5625 não. O JSON marca `ci_bloquearia_pr: ["pr_piorem_prompt"]`.

2. *Pergunta (armadilha):* Por que usar filtro de paths no workflow?

   *Resposta:* Para não gastar tempo e custo rodando eval quando o PR não mexe em prompt, modelo ou busca. O exemplo da Promptfoo monitora `prompts/**`. [[4]](https://www.promptfoo.dev/docs/integrations/github-action/)

3. *Pergunta (número):* Qual baseline e qual taxa falharam no exemplo simulado?

   *Resposta:* Baseline 0,6875; a rodada `pr_piorem_prompt` ficou com taxa 0,5625 (9/16), abaixo do mínimo 0,6375.

## Referências

1. Braintrust. *Evaluate systematically*. https://www.braintrust.dev/docs/guides/evals (acesso em 2026-12-14).
2. Hamel Husain. *Your AI Product Needs Evals*. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).
3. Promptfoo. *Testing Prompts with GitHub Actions*. https://www.promptfoo.dev/docs/integrations/github-action/ (acesso em 2026-12-14).
4. Promptfoo. *Testing Prompts with GitHub Actions*. https://www.promptfoo.dev/docs/integrations/github-action/ (acesso em 2026-12-14).
5. Promptfoo. *Testing Prompts with GitHub Actions*. https://www.promptfoo.dev/docs/integrations/github-action/ (acesso em 2026-12-14).
6. Braintrust. *Evaluate systematically*. https://www.braintrust.dev/docs/guides/evals (acesso em 2026-12-14).
7. Braintrust. *Evaluate systematically*. https://www.braintrust.dev/docs/guides/evals (acesso em 2026-12-14).
8. Hamel Husain. *Your AI Product Needs Evals*. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).