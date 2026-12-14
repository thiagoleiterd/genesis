---
status: verificado
etapas_criticas: [tarefa, golden set, candidatos, métricas, decisão, produção]
resumo_modulo: "Trocar o modelo por etapa conforme dificuldade: medir com golden set, comparar custo e acurácia, e rotear tarefas baratas para modelos menores."
revisar_em: 2027-06-14
---

# Escolha de modelo

## Definição

**Escolha de modelo** é o processo de decidir qual modelo de linguagem (ou qual combinação de modelos) atende cada etapa de um fluxo, equilibrando capacidade, velocidade e custo em vez de usar sempre o mais caro. [[1]](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model) A decisão deve ser validada com testes no seu dado real — benchmark específico do caso de uso — e não só com impressão. [[2]](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model)

## Exemplo Real

Marina (cenário ilustrativo, a mesma do [golden set](../../04-evals/golden-set/README.md)) mantém um pipeline de suporte com sete tipos de tarefa. Ela montou um golden set sintético: cada tarefa exige um modelo mínimo (Haiku para classificar e extrair, Sonnet para políticas, Opus para código e planejamento). Antes de pagar Opus em tudo, ela roda um script em Python 3.12 (stdlib, `make example`, Docker 256 MB, sem rede, 2026-12-14) com preços públicos da Anthropic para Claude Haiku, Sonnet e Opus 5.5 (valores por milhão de tokens, sujeitos a mudança):

| Estratégia | Acurácia no golden sintético | Custo estimado (7 tarefas, 800 in + 120 out cada) | Latência média (simulada) |
| --- | --- | --- | --- |
| Tudo Opus | 100% (7/7) | US$ 0,0392 | 900 ms |
| Tudo Sonnet | 71,4% (5/7) | US$ 0,0196 | 450 ms |
| Tudo Haiku | 42,9% (3/7) | US$ 0,00098 | 200 ms |
| Roteado por etapa | 100% (7/7) | US$ 0,01722 | 471 ms |

Saída do script:

```
tarefas 7
tudo_opus {'acuracia': 1.0, 'custo_usd': 0.0392, 'lat_media_ms': 900}
roteado {'acuracia': 1.0, 'custo_usd': 0.01722, 'lat_media_ms': 471.429}
economia_vs_tudo_opus 0.561
```

O roteamento mantém 100% de acertos e corta ~56% do custo face a usar Opus em todas as etapas. A latência média simulada sobe em relação a “tudo Haiku”, mas a acurácia salta 57 pontos percentuais. Marina pergunta: isso vale em produção ou só no papel?

## Como Funciona na Prática

A documentação da Anthropic separa dois pontos de partida. No caminho *efficiency-first*, começa-se com um modelo mais rápido e barato, como Claude Haiku 5.5, testa-se o caso e só se escala se faltar capacidade. [[3]](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model) No caminho *capability-first*, implementa-se com o modelo mais forte e só depois se busca eficiência (incluindo baixar o parâmetro **effort**, que troca inteligência por latência e custo dentro do mesmo modelo). [[1]](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model)

Marina já tem golden set: cada tarefa virou critério objetivo de passou/falhou. Sem isso, ela compararia médias de custo sem ver quais fluxos quebraram — o mesmo problema de 10 contra 11 casos no card de golden set. Com o conjunto, ela monta a tabela de candidatos. Preços de referência (2026-12-14, podem mudar): Haiku 5.5 a partir de US$ 0,10 / MTok de entrada e US$ 0,50 / MTok de saída; Sonnet 5.5 a US$ 2 / US$ 10; Opus 5.5 a US$ 4 / US$ 20. [[5]](https://platform.claude.com/docs/en/about-claude/models/overview) [[6]](https://platform.claude.com/docs/en/about-claude/models/overview) [[7]](https://platform.claude.com/docs/en/about-claude/models/overview) Na mesma página, Haiku aparece como latência *Fastest* e Opus/Sonnet como *Fast* ou *Moderate* — a ordenação guia expectativa, mesmo quando o milissegundo exato depende de carga e prompt. [[8]](https://platform.claude.com/docs/en/about-claude/models/overview)

Com números de preço reais e acurácia do golden sintético, a **roteagem por etapa** fica clara: tarefas simples ficam em Haiku, julgamentos em Sonnet, raciocínio pesado em Opus. A Anthropic descreve o padrão multimodelo como parear um modelo de menor custo com um de fronteira, para que a maior parte dos tokens seja cobrada na tarifa menor. [[4]](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model) O script de Marina é uma versão em miniatura: 7 tarefas, tokens fixos, latência inventada para ordenar estratégias — em produção ela mediria p95 com tráfego real e revalidaria após cada troca de snapshot de modelo.

Gateways como o OpenRouter expõem centenas de modelos num endpoint e podem escolher opção mais custo-efetiva por requisição (com fallbacks automáticos), útil quando o fornecedor não é único. [[9]](https://openrouter.ai/docs/quickstart) Isso não substitui o golden set: só facilita trocar o slug depois que Marina sabe qual capacidade precisa.

## Diagrama

![Escolha de modelo: golden set compara candidatos por métricas e decide roteamento para produção](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Tarefa:* etapa do fluxo que precisa de um modelo.
- *Golden set:* benchmark fixo que mede passou/falhou no seu dado.
- *Candidatos:* modelos possíveis (Haiku, Sonnet, Opus, etc.).
- *Métricas:* custo, latência e acurácia calculados por estratégia.
- *Decisão:* roteagem por etapa ou modelo único.
- *Produção:* configuração publicada, com observabilidade por etapa.

## Trade-offs e Armadilhas Comuns

- Usar o modelo mais capaz em tudo simplifica operação, mas o exemplo mostra ~56% de custo a mais com o mesmo 100% de acertos no golden sintético quando se compara “tudo Opus” vs roteado.
- Usar o modelo mais barato em tudo economiza (US$ 0,00098 no exemplo), mas perde mais da metade das tarefas no golden sintético — custo baixo com produto quebrado.
- Preços e IDs de modelo mudam; a tabela da Anthropic traz data de corte e política de aposentadoria — replaneje orçamento quando migrar snapshot.
- Latência do script é simulada; capacidade real exige evals com seu texto, ferramentas e idioma.
- Roteamento multimodelo adiciona complexidade de observabilidade (qual modelo atendeu qual etapa) e de versionamento de prompts por modelo.

## Termos Novos

- **Escolha de modelo** — decisão de qual modelo (ou combinação) usar em cada etapa, equilibrando capacidade, velocidade e custo com evals no seu dado.
- **Roteagem por etapa** — atribuir modelos diferentes a etapas distintas do mesmo fluxo, conforme a dificuldade medida em evals.
- **Effort** — parâmetro (em modelos compatíveis da Anthropic) que reduz ou aumenta esforço de raciocínio, afetando latência e custo no mesmo modelo.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina pode publicar “tudo Haiku” ou o roteamento por etapa do exemplo. Qual escolha o doc apoia para manter qualidade e o que ela perde se insistir no mais barato?

   *Resposta:* O roteamento por etapa, porque mantém 100% no golden sintético com custo US$ 0,01722, enquanto “tudo Haiku” cai para 42,9% de acurácia mesmo custando US$ 0,00098. Ela economiza dinheiro mas quebra mais da metade das tarefas.

2. *Pergunta (falha ou armadilha):* O time quer trocar Sonnet por Haiku em todas as etapas intermediárias porque a latência simulada caiu. Que evidência o doc exige antes dessa mudança?

   *Resposta:* Benchmark específico do caso de uso (golden set) com os prompts e dados reais, comparando acurácia, qualidade e edge cases — não só latência ou custo médio. [[2]](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model)

3. *Pergunta (número, limite ou caso novo):* No script de Marina, quanto o roteamento economizou versus usar Opus em todas as sete tarefas, e qual acurácia cada estratégia “tudo um modelo” atingiu?

   *Resposta:* Economia de 0,561 (cerca de 56%) no custo estimado; “tudo Opus” 100%, “tudo Sonnet” 71,4%, “tudo Haiku” 42,9%. Preços de referência datam de 2026-12-14 e podem mudar.

## Referências

1. Anthropic. *Choosing the right model*, Establish key criteria. https://platform.claude.com/docs/en/about-claude/models/choosing-a-model (acesso em 2026-12-14).
2. Anthropic. *Choosing the right model*, Decide whether to upgrade. https://platform.claude.com/docs/en/about-claude/models/choosing-a-model (acesso em 2026-12-14).
3. Anthropic. *Choosing the right model*, Option 1 efficiency-first. https://platform.claude.com/docs/en/about-claude/models/choosing-a-model (acesso em 2026-12-14).
4. Anthropic. *Choosing the right model*, Combine models. https://platform.claude.com/docs/en/about-claude/models/choosing-a-model (acesso em 2026-12-14).
5. Anthropic. *Models overview*, tabela Haiku 5.5. https://platform.claude.com/docs/en/about-claude/models/overview (acesso em 2026-12-14).
6. Anthropic. *Models overview*, tabela Sonnet 5.5. https://platform.claude.com/docs/en/about-claude/models/overview (acesso em 2026-12-14).
7. Anthropic. *Models overview*, tabela Opus 5.5. https://platform.claude.com/docs/en/about-claude/models/overview (acesso em 2026-12-14).
8. Anthropic. *Models overview*, Comparative latency. https://platform.claude.com/docs/en/about-claude/models/overview (acesso em 2026-12-14).
9. OpenRouter. *Quick Start*, introdução. https://openrouter.ai/docs/quickstart (acesso em 2026-12-14).