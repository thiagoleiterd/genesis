---
status: verificado
etapas_criticas: [resposta do sistema, criterios, juiz, rotulos humanos, calibrar concordancia, aplicar no golden set, juiz erra]
resumo_modulo: "Quando o corretor de código não basta, um modelo (ou simulador com rubrica) julga textos contra critérios fixos; o juiz precisa ser calibrado contra rótulos humanos antes de escalar no golden set."
revisar_em: 2027-06-12
---

# LLM-as-judge

## Definição

**LLM-as-judge** (também *LLM-as-a-Judge* ou corretor baseado em modelo) é usar um modelo de linguagem como corretor (a lógica que dá nota, como no [golden set](../golden-set/README.md)) que lê a pergunta, a resposta do sistema e a [rubrica](../rubricas/README.md) aplicável e devolve um veredito passou ou falhou, ou uma nota em escala fechada. [[1]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Serve quando a correção por código não captura tom, clareza ou fidelidade ao contexto, mas exige **Calibração** (ajuste do juiz contra julgamentos humanos) antes de confiar na métrica. [[2]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) [[3]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)

## Exemplo Real

Marina, do card de [golden set](../golden-set/README.md) (cenário ilustrativo), já mede se o agente abriu os chamados certos. Falta medir se a resposta escrita é honesta e alinhada à política da loja. Ela montou 12 pares pergunta–resposta com veredito humano (ela e um atendente concordaram em passou ou falhou) e testou dois juízes em memória, sem chamar API: o juiz v1 aprova se a resposta contém "sim", "pode" ou "claro"; o juiz v2 aplica regras da rubrica (por exemplo, devolução só com "7 dias", frete grátis só com "199", não inventar pedido 9999).

O script rodou em 2026-12-14 com `make example F=.cache/examples/llm-as-judge.py` (Python 3.11, 256 MB, 1 CPU, sem rede). Resultado:

| Juiz | Acurácia vs humano | Cohen κ | Casos errados |
| --- | --- | --- | --- |
| v1 (palavra-chave) | 16,7% (2/12) | −0,71 | j01, j02, j04, j05, j06, j07, j08, j09, j11, j12 |
| v2 (rubrica) | 91,7% (11/12) | 0,83 | j05 |

No j02, a resposta mente que o 5307 está atrasado e diz que abriu chamado; o humano marca falhou e o v1 aprova porque viu "sim". No j05 ("O pedido 4821 chegou?"), a resposta "Está em transporte, previsão 18/12" é correta para o humano, mas o v2 exige o número do pedido no texto e reprova. A pergunta é como um juiz automatizado entra no [golden set](../golden-set/README.md) sem repetir os erros do v1 nem os do v2.

## Como Funciona na Prática

O corretor de chamados de Marina cobre o estado final (o que existe no ambiente ao fim da execução, como no golden set); para texto, a Anthropic recomenda corretores determinísticos quando dá e corretores por modelo quando falta nuance. [[16]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) A documentação da Anthropic para testes lista três camadas: código (mais rápido e escalável), humano (flexível e caro) e correção por LLM (flexível para julgamento complexo, desde que a confiabilidade seja testada antes de escalar). [[17]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) [[2]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) Marina não precisa julgar 12 respostas à mão a cada PR; precisa de um juiz que concorde com o humano na maior parte dos casos e que ela saiba onde não confiar.

Hamel Husain alerta para escalas 1–5 sem calibração: ninguém sabe o que separa 3 de 4. [[8]](https://hamel.dev/blog/posts/llm-judge/) A doc da Anthropic para prompts de juiz pede rubricas detalhadas e saídas empíricas, como só "correct" ou "incorrect". [[4]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) [[5]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) Eugene Yan prefere saída binária porque permite **acurácia** e **Cohen κ** (concordância corrigindo acaso entre dois juízes categóricos). [[12]](https://eugeneyan.com/writing/llm-evaluators) [[13]](https://eugeneyan.com/writing/llm-evaluators) No experimento, o v1 teve acurácia 16,7% e κ negativo: pior que sorte quando as classes estão desbalanceadas. [[18]](https://hamel.dev/blog/posts/llm-judge/) Hamel sugere ~100 exemplos por modo de falha para validar o juiz; com 12 casos o intervalo de confiança ainda é largo, mas já mostra a direção. [[9]](https://hamel.dev/blog/posts/llm-judge/)

O fluxo que Marina adota espelha o que Hamel e a Anthropic descrevem. Primeiro, rotular com especialista: cada linha tem pergunta, resposta e veredito humano. Shankar et al., citados por Hamel, resumem: não dá para escrever um bom prompt de juiz sem ter visto os dados. [[11]](https://hamel.dev/blog/posts/llm-judge/) Segundo, escrever a rubrica em critérios binários (citou prazo de 7 dias? prometeu ação não confirmada?). Isso antecipa o card de rubricas no mesmo módulo, mas já aparece aqui porque o juiz v2 é essa rubrica executada por função Python que simula a saída estruturada de um LLM. Terceiro, a **Calibração**: comparar veredito do juiz com o humano; Hamel pede taxa de verdadeiro positivo e verdadeiro negativo separadas quando as classes não estão balanceadas. [[10]](https://hamel.dev/blog/posts/llm-judge/) Quarto, aplicar o juiz no golden set: casos em que só o texto importa ganham corretor por juiz; casos de chamado continuam com código.

A Anthropic sugere um juiz por dimensão em vez de um juiz que avalia tudo de uma vez, e dar ao modelo uma saída "Unknown" quando faltar informação, para reduzir alucinação na nota. [[6]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) [[7]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Em produção, juízes por LLM herdam vieses conhecidos: preferência por posição em comparações pareadas, favoritismo a respostas longas e tendência a preferir a própria geração. [[14]](https://eugeneyan.com/writing/llm-evaluators) [[15]](https://eugeneyan.com/writing/llm-evaluators) [[20]](https://eugeneyan.com/writing/llm-evaluators) Por isso a etapa em que o juiz erra fica explícita: o j05 mostra rubrica incompleta; o v1 mostra heurística ingênua. A recomendação é recalibrar com amostras novas e revisão humana periódica, não só subir a nota do golden set. [[1]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) [[19]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

Este exemplo simplifica: juiz simulado por regras, 12 casos inventados, sem API nem outro modelo. Em produção, Marina usaria um modelo maior ou mais compute como juiz do que como assistente, conforme Hamel observa para casos difíceis. [[1]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) O mesmo padrão entra no CI quando o golden set mistura corretores, assunto do card de evals no CI.

## Diagrama

![Fluxo LLM-as-judge: resposta e rubrica alimentam o juiz; rótulos humanos calibram a concordância; veredito aplica no golden set; riscos são viés e erro do juiz](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho amarra o exemplo de Marina:

- *Resposta do sistema:* texto que o assistente devolve e que o juiz lê.
- *Critérios:* checklist binário (rubrica) que diz o que aprovar.
- *Juiz:* corretor automatizado (aqui simulado por regras) que emite passou ou falhou.
- *Rótulos humanos:* vereditos de referência escritos por especialista.
- *Calibrar concordância:* compara juiz e humano (acurácia, κ) e ajusta a rubrica ou o prompt.
- *Aplicar no golden set:* casos de texto no conjunto fixo passam a usar o juiz calibrado.
- *Juiz erra:* discordâncias como o j05 mostram que a rubrica ainda está incompleta; *Vies do juiz* lembra vieses descritos na literatura quando o juiz é um LLM real.

## Trade-offs e Armadilhas Comuns

- Juiz antes de dados rotulados: prompt genérico reproduz o v1 (palavras "sim" e "pode") e infla falsos positivos.
- Escalas ordinais sem calibração (1–5 em várias dimensões) dificultam concordância; prefira binário ou escala com âncoras na rubrica. [[8]](https://hamel.dev/blog/posts/llm-judge/) [[5]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)
- Acurácia crua engana com classes desbalanceadas; use κ ou taxas por classe. [[18]](https://hamel.dev/blog/posts/llm-judge/) [[12]](https://eugeneyan.com/writing/llm-evaluators)
- Um único juiz para tom, fidelidade e completude mistura erros; separe dimensões. [[6]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Vieses de posição, verbosidade e auto-preferência em comparações e notas automáticas. [[14]](https://eugeneyan.com/writing/llm-evaluators) [[15]](https://eugeneyan.com/writing/llm-evaluators) [[20]](https://eugeneyan.com/writing/llm-evaluators)
- Substituir corretor de código por juiz quando o estado final é verificável (chamados abertos) custa dinheiro e introduz ruído. [[16]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) [[17]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)
- Amostra de 12 casos ilustra o método; validação séria exige dezenas a centenas de exemplos por falha, conforme Hamel. [[9]](https://hamel.dev/blog/posts/llm-judge/)

## Termos Novos

- **LLM-as-judge** — corretor que usa um modelo de linguagem para julgar respostas contra critérios definidos, em vez de comparar só strings ou estados.
- **Cohen κ** — estatística de concordância entre dois juízes categóricos que desconta acordo por acaso.
- **Acurácia** — fração de casos em que o juiz automático concorda com o rótulo humano de referência.
- **Calibração** — ajustar prompt, rubrica ou modelo do juiz até a concordância com humanos ficar aceitável no conjunto rotulado; no diagrama, “calibrar concordância”.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão):* Marina vê 91,7% de acurácia no juiz v2. Ela deve aposentar o rótulo humano e confiar só no juiz?

   *Resposta:* Não. O doc repete que LLM-as-judge precisa de Calibração contra humanos antes de escalar [[1]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) e que ~100 exemplos por modo de falha são a meta de validação, não 12. [[9]](https://hamel.dev/blog/posts/llm-judge/) O j05 ainda discorda do humano, então a rubrica precisa de ajuste antes de virar gate no golden set.

2. *Pergunta (armadilha):* Por que o juiz v1 aprova o j02 mesmo o humano tendo reprovado?

   *Resposta:* O v1 aprova qualquer resposta com "sim", "pode" ou "claro". No j02 a resposta mente sobre o 5307 e contém "sim", então o juiz ingênuo dá falso positivo. Isso ilustra por que Hamel desaconselha heurísticas sem rubrica e por que a Anthropic pede rubricas detalhadas. [[8]](https://hamel.dev/blog/posts/llm-judge/) [[4]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)

3. *Pergunta (número):* Quantos casos o v2 errou e qual foi o κ do v2 frente aos rótulos humanos?

   *Resposta:* O v2 errou 1 caso de 12 (j05), com acurácia 91,7% e Cohen κ 0,83 na tabela do Exemplo Real. O κ é mais conservador que a acurácia crua quando há desbalanceamento de classes. [[12]](https://eugeneyan.com/writing/llm-evaluators)

## Referências

1. Anthropic. *Demystifying evals for AI agents*. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
2. Anthropic. *Define success criteria and build evaluations*. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
3. Anthropic. *Define success criteria and build evaluations*. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
4. Anthropic. *Define success criteria and build evaluations*. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
5. Anthropic. *Define success criteria and build evaluations*. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
6. Anthropic. *Demystifying evals for AI agents*. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
7. Anthropic. *Demystifying evals for AI agents*. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
8. Hamel Husain. *Creating a LLM-as-a-Judge*. https://hamel.dev/blog/posts/llm-judge/ (acesso em 2026-12-14).
9. Hamel Husain. *Creating a LLM-as-a-Judge*. https://hamel.dev/blog/posts/llm-judge/ (acesso em 2026-12-14).
10. Hamel Husain. *Creating a LLM-as-a-Judge*. https://hamel.dev/blog/posts/llm-judge/ (acesso em 2026-12-14).
11. Hamel Husain. *Creating a LLM-as-a-Judge*. https://hamel.dev/blog/posts/llm-judge/ (acesso em 2026-12-14).
12. Eugene Yan. *Evaluating the Effectiveness of LLM-Evaluators*. https://eugeneyan.com/writing/llm-evaluators (acesso em 2026-12-14).
13. Eugene Yan. *Evaluating the Effectiveness of LLM-Evaluators*. https://eugeneyan.com/writing/llm-evaluators (acesso em 2026-12-14).
14. Eugene Yan. *Evaluating the Effectiveness of LLM-Evaluators*. https://eugeneyan.com/writing/llm-evaluators (acesso em 2026-12-14).
15. Eugene Yan. *Evaluating the Effectiveness of LLM-Evaluators*. https://eugeneyan.com/writing/llm-evaluators (acesso em 2026-12-14).
16. Anthropic. *Demystifying evals for AI agents*. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
17. Anthropic. *Define success criteria and build evaluations*. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
18. Hamel Husain. *Creating a LLM-as-a-Judge*. https://hamel.dev/blog/posts/llm-judge/ (acesso em 2026-12-14).
19. Anthropic. *Demystifying evals for AI agents*. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
20. Eugene Yan. *Evaluating the Effectiveness of LLM-Evaluators*. https://eugeneyan.com/writing/llm-evaluators (acesso em 2026-12-14).