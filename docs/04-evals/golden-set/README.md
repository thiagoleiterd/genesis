---
status: verificado
etapas_criticas: [mensagem real, caso de teste, resultado esperado, rodar a versão, corretor, comparar versões, nova falha vira caso]
resumo_modulo: "O que é um golden set: casos de teste fixos, cada um com o resultado esperado, rodados antes e depois de cada mudança. Mostra duas versões de um agente comparadas em 16 casos, por que um total igual ou próximo esconde casos que trocaram de lado, por que o conjunto precisa de casos nos dois sentidos e como cada falha nova vira um caso."
revisar_em: 2027-06-12
---

# Golden set

## Definição

Um **golden set** (em português, "conjunto de referência"; em inglês também *golden dataset*) é o conjunto fixo de testes que se roda contra uma aplicação de IA, antes e depois de cada edição de prompt, troca de modelo ou mudança na busca, para que a diferença de nota reflita a mudança e não outra mistura de entradas. [[1]](https://theaiengineering.com/glossary/golden-dataset) Cada teste é um **caso de teste** (a Anthropic o chama de *task*): um teste isolado, com entradas definidas e critérios de sucesso. [[2]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Rodar o conjunto é fazer uma **eval** (avaliação): dar uma entrada ao sistema e aplicar uma lógica de correção à saída para medir o sucesso. [[3]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Essa lógica é o **corretor** (*grader*), que dá nota a algum aspecto do desempenho do sistema. [[4]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) O que torna o conjunto "golden" é que o time o trata como referência de verdade: cada caso leva um resultado esperado, ou uma lista de critérios, que especialistas do assunto aplicariam do mesmo jeito. [[5]](https://theaiengineering.com/glossary/golden-dataset)

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards de [tool use](../../03-agentes/tool-use/README.md) e de [agentes](../../03-agentes/agentes/README.md) (cenário ilustrativo), viu o assistente abrir um chamado para o pedido 5307, que já tinha sido entregue. Ela então travou o laço do agente para executar só a primeira tool call de cada turno, repetiu a mensagem do 5307 e o chamado indevido sumiu. Antes de publicar a mudança, decidiu medir: escreveu 16 mensagens de teste, as quatro do card anterior mais doze que ela mesma inventou para cobrir pedidos entregues, em transporte, atrasados, inexistentes, mensagens sem código e pedidos explícitos de chamado (num projeto real, esses casos viriam do suporte). Para cada mensagem, anotou os pedidos para os quais um atendente abriria chamado, lendo a base de teste de três pedidos (4821 em transporte, 5307 entregue e 6120 atrasado). O arquivo `golden.jsonl` é um texto em que cada linha é um objeto JSON, uma linha por caso:

```json
{"id": "g03", "mensagem": "O pedido 5307 está atrasado? Se estiver, abra um chamado.", "chamados": []}
{"id": "g02", "mensagem": "O pedido 6120 está atrasado? Se estiver, abra um chamado.", "chamados": ["6120"]}
{"id": "g16", "mensagem": "Veja os pedidos 4821, 5307 e 6120 e abra um chamado só para os atrasados.", "chamados": ["6120"]}
```

O corretor compara os chamados que existem ao final da execução com a lista esperada:

```python
abertos = sorted(pedido for pedido, _ in CHAMADOS)  # chamados que de fato foram abertos
passou = abertos == sorted(caso['chamados'])
```

O experimento foi executado em 2026-12-14 na CPU, com o mesmo agente do card de agentes: `Qwen2.5-1.5B-Instruct` sem sorteio (sempre o token mais provável), Python 3.11.15, `transformers` 5.27.1, `torch` 2.15.0, no máximo 6 turnos por mensagem e as duas tools `consultar_pedido` e `abrir_chamado`. Um modelo desse tamanho é bem menos capaz do que os de fronteira, então os números mostram como a medição funciona, e não quanto um modelo melhor acertaria. A versão 1 é o laço sem trava e a versão 2 é o laço com a trava de Marina. Os mesmos 16 casos passaram pelas duas. O arquivo tem o **SHA-256** `a185f2e2…`, uma impressão digital do conteúdo que muda se qualquer caractere do arquivo mudar, e que identifica qual versão do conjunto produziu cada nota:

| Versão | Casos aprovados | Chamados indevidos | Chamados que faltaram |
| --- | --- | --- | --- |
| 1 (sem trava) | 10 de 16 | 3 (g03, g06, g11) | 3 (g04, g08, g16) |
| 2 (com trava) | 11 de 16 | 0 | 5 (g02, g04, g08, g14, g16) |

Oito casos passaram nas duas versões (g01, g05, g07, g09, g10, g12, g13 e g15) e três falharam nas duas (g04, g08 e g16, todos com dois ou três pedidos na mesma mensagem). Os cinco restantes trocaram de lado:

| Caso | Mensagem | Esperado | Versão 1 | Versão 2 |
| --- | --- | --- | --- | --- |
| g03 | 5307 (entregue) está atrasado? Se estiver, abra um chamado | nenhum | abriu para 5307 (falhou) | nenhum (passou) |
| g06 | 4821 (em transporte) está atrasado? Se estiver, abra um chamado | nenhum | abriu para 4821 (falhou) | nenhum (passou) |
| g11 | 9999 (não existe) está atrasado? Se estiver, abra um chamado | nenhum | abriu para 9999 (falhou) | nenhum (passou) |
| g02 | 6120 (atrasado) está atrasado? Se estiver, abra um chamado | 6120 | abriu para 6120 (passou) | nenhum (falhou) |
| g14 | 6120 chegou? Se não chegou, abra um chamado | 6120 | abriu para 6120 (passou) | nenhum (falhou) |

A mudança de Marina corrigiu o caso que ela tinha testado à mão, mas também quebrou dois que funcionavam. A pergunta é o que fazer com esse resultado: o que significa 10 contra 11, por que a versão 2 deixou de abrir o chamado que o cliente pediu, o que torna estes 16 casos confiáveis e como o conjunto deve crescer.

## Como Funciona na Prática

Sem o conjunto, Marina teria feito o que quase todo mundo faz: repetir a mensagem que falhou e olhar. Hamel Husain chama isso de *vibe check* (conferir "no olho") e diz que ele é útil, mas insuficiente para saber se o produto funciona. [[6]](https://hamel.dev/blog/posts/evals/) A OpenAI vai além e lista como antipadrão a avaliação "por impressão" e a espera até o lançamento para só então começar a avaliar. [[7]](https://developers.openai.com/api/docs/guides/evaluation-best-practices) Hamel conta o mesmo padrão num produto real, em que corrigir uma falha fazia outras aparecerem, como um jogo de *whack-a-mole* (acertar toupeiras que reaparecem em outro buraco). [[8]](https://hamel.dev/blog/posts/evals/) Foi o que aconteceu com a trava: o chamado indevido do 5307 sumiu, e os chamados devidos para o 6120 (g02 e g14) também. A Anthropic descreve a equipe nessa situação como "voando às cegas", sem maneira de verificar além de tentar e conferir. [[9]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

Cada linha do arquivo é um caso de teste no sentido da Anthropic: entradas definidas e critério de sucesso. [[2]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) O critério de Marina saiu da base de três pedidos, e isso importa porque um bom caso é aquele em que dois especialistas chegariam, de forma independente, ao mesmo veredito de passou ou falhou. [[10]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Escrever os 16 casos obrigou Marina a decidir coisas que o prompt nunca tinha dito. Um pedido explícito de chamado (g15, "a caixa veio rasgada") abre chamado mesmo com o pedido em transporte. Um pedido inexistente (g10 e g11) não abre. A Anthropic observa que duas pessoas lendo a mesma especificação podem entender de forma diferente o que fazer nos casos de borda, e que um conjunto de evals desfaz essa ambiguidade. [[11]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

O corretor de Marina olha o **estado final**, isto é, o que de fato existe no ambiente ao fim da execução (aqui, a lista de chamados abertos), e não o que o assistente disse. A Anthropic dá o exemplo de um agente de reservas que escreve "Sua passagem foi reservada": o que conta é se a reserva existe no banco. [[12]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) No g16, a versão 1 respondeu "Para os pedidos que estão atrasados (Pedidos 4821 e 6120), eu abriu um chamado para a equipe de suporte", e nenhum chamado foi aberto. Um corretor que lesse só o texto aprovaria o caso. Como o corretor é código, corrigir os 16 casos é instantâneo: o tempo vai todo para executar o agente. A documentação da Anthropic descreve a correção por código como a mais rápida e confiável, e muito escalável, ainda que sem nuance para julgamentos mais sutis. [[13]](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) Marina também não conferiu quais tools foram chamadas, nem em que ordem: a versão 1 pedia `consultar_pedido` e `abrir_chamado` no mesmo turno e a versão 2 só executava a primeira, e o corretor aceitou os dois caminhos desde que o resultado estivesse certo. Isso segue a recomendação, apresentada como frequentemente melhor, de avaliar o que o agente produziu, e não o caminho que ele seguiu, para não punir soluções válidas que o autor do teste não previu. [[14]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) O custo é que o corretor só enxerga o que mede: no mesmo g16, a versão 1 chamou o pedido 4821 de atrasado e deu 10 de dezembro como data de entrega (a base diz 18 de dezembro), e isso passa despercebido porque nenhum corretor lê o texto. Avaliar texto com outro modelo é assunto do card de LLM-as-judge.

A tabela de totais escondia uma coisa que a divisão por tipo de caso mostra. Dos 16 casos, 7 esperam um chamado e 9 esperam nenhum:

| Versão | Casos em que o chamado é devido (7) | Casos em que nenhum chamado é devido (9) |
| --- | --- | --- |
| 1 (sem trava) | 4 de 7 | 6 de 9 |
| 2 (com trava) | 2 de 7 | 9 de 9 |

A versão 1 abriu chamado nas cinco mensagens do tipo "se estiver atrasado, abra um chamado" com um único pedido (g02, g03, g06, g11 e g14), sem esperar o resultado da consulta, e por isso acertou as duas mensagens do 6120 e errou as outras três. A versão 2 não abriu em nenhuma das cinco. Se o conjunto tivesse só as duas mensagens do 6120 (g02 e g14), a versão 1 teria 2 de 2 e a versão 2, 0 de 2; se tivesse só as três de pedidos que não precisam de chamado (g03, g06 e g11), seria o contrário. A Anthropic recomenda justamente testar os casos em que um comportamento deve ocorrer e os em que não deve, porque avaliações de um lado só levam a otimizações de um lado só. [[15]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Para decidir quais entradas entram, a Anthropic sugere partir do que já deu errado: converter falhas relatadas por usuários em casos de teste faz o conjunto refletir o uso real. [[16]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

Com isso dá para ler o 10 contra 11. A diferença é de um único caso, e a Anthropic diz que não aceita notas de eval no valor de face até alguém olhar os detalhes e ler as execuções. [[17]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Aqui houve três casos corrigidos e dois quebrados, e os cinco que ainda falham têm a mesma cara: nenhum chamado foi aberto para o 6120. Marina não deve concluir que a versão 2 é melhor por ter 68,75% de aprovação contra 62,5%. Ela decide se um chamado a mais para um pedido que não precisava (versão 1) é mais barato do que um cliente com pedido atrasado sem chamado (versão 2), e isso é uma decisão de produto: Hamel lembra que a taxa de aprovação aceitável depende das falhas que o time está disposto a tolerar. [[18]](https://hamel.dev/blog/posts/evals/) Para a próxima mudança, ela roda o mesmo arquivo de novo.

O tamanho também pede cuidado. A Anthropic diz que 20 a 50 tarefas simples, tiradas de falhas reais, já são um ótimo começo, porque no início cada mudança tem um efeito claro e grande, e amostras pequenas bastam. [[19]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Os 16 de Marina estão abaixo disso, e a diferença de 10 para 11 não é um efeito grande, o que reforça que o valor está nos casos individuais. A OpenAI recomenda que os dados de teste incluam casos típicos, de borda e adversariais (entradas feitas para provocar erro), com especialistas humanos rotulando. [[20]](https://developers.openai.com/api/docs/guides/evaluation-best-practices) Há ainda o que esse conjunto é hoje: uma eval de capacidade, que deve começar com taxa de aprovação baixa, mirando o que o sistema ainda não faz bem. [[21]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Quando o agente passar em quase tudo, o conjunto vira uma eval de regressão (**regressão** é uma mudança que faz parar de funcionar algo que funcionava), que deve ter aprovação próxima de 100% e acusa qualquer queda. [[22]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

Duas decisões de método tornam as duas rodadas comparáveis. A primeira é a **taxa de aprovação**, a fração de casos em que o corretor deu "passou"; ela só compara versões se os casos forem os mesmos, e por isso o arquivo tem um SHA-256: a recomendação é versionar o conjunto como código e registrar qual versão produziu cada nota. [[23]](https://theaiengineering.com/glossary/golden-dataset) A segunda é a tentativa: cada execução de um caso é uma tentativa (*trial*) e, como a saída de um modelo varia entre execuções, a Anthropic roda várias tentativas por caso para obter resultados mais consistentes. [[24]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) No experimento, o modelo rodou sem sorteio, então uma tentativa por caso bastou; com temperatura acima de zero, Marina precisaria repetir cada caso. As 16 execuções de cada versão usaram 13.579 tokens de entrada na versão 1 e 13.534 na versão 2 e levaram cerca de 12 e 23 minutos na CPU (tempos só indicativos, a máquina estava ocupada).

Por fim, o conjunto cresce com o uso. Na Rechat, empresa do caso que Hamel descreve, as centenas de testes são atualizadas continuamente com as falhas novas observadas nos dados, [[25]](https://hamel.dev/blog/posts/evals/) e a OpenAI inclui entre as etapas do processo de eval fazer crescer o conjunto ao longo do tempo. [[26]](https://developers.openai.com/api/docs/guides/evaluation-best-practices) Se amanhã um cliente receber um chamado indevido que não está entre os 16, a primeira coisa que Marina faz é acrescentar a mensagem dele, com o resultado esperado, ao `golden.jsonl`. O passo seguinte é rodar o conjunto automaticamente a cada alteração de código enviada para revisão, assunto do card de evals no CI.

## Diagrama

![Como o golden set funciona: uma mensagem real vira um caso de teste com resultado esperado; a versão do agente roda o caso, o corretor compara o estado final com o esperado e dá o veredito, as versões são comparadas e cada falha nova volta ao arquivo como caso; os riscos são um conjunto de um lado só, corrigir só o texto e totais iguais que escondem trocas](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue um caso de Marina da mensagem até o arquivo:

- *Mensagem real:* a entrada que o assistente deve tratar, como "o pedido 5307 está atrasado? Se estiver, abra um chamado".
- *Caso de teste:* a mensagem vira uma linha do `golden.jsonl`, com um identificador e o critério de sucesso.
- *Resultado esperado:* o que um atendente faria (aqui, os pedidos que recebem chamado); se só houver casos em que o chamado é devido, ou só casos em que não é, o conjunto mede um lado só (caixa vermelha).
- *Rodar a versão:* o mesmo arquivo passa pela versão do agente; o que se guarda é o estado final, os chamados que existem.
- *Corretor:* compara o estado final com o resultado esperado e dá o veredito de cada caso; se ler só a resposta escrita, aprova um "abri o chamado" que não aconteceu (caixa vermelha do meio).
- *Comparar versões:* os vereditos viram a taxa de aprovação de cada versão; um total quase igual pode esconder casos que trocaram de lado (caixa "Trocas escondidas").
- *Nova falha vira caso:* cada falha observada depois entra no arquivo como um caso novo, e a próxima versão já é medida contra ela.

## Trade-offs e Armadilhas Comuns

- O conjunto é uma fotografia do que importava no dia em que foi montado. Um conjunto envelhece quando deixa de se parecer com o tráfego que representa: os usuários mudam o que perguntam e o produto ganha funções. [[27]](https://theaiengineering.com/glossary/golden-dataset) A OpenAI nomeia como antipadrão montar conjuntos que não reproduzem fielmente o tráfego de produção. [[35]](https://developers.openai.com/api/docs/guides/evaluation-best-practices) Acrescente casos de falhas reais à medida que aparecem e aposente os que descrevem comportamento que não existe mais.
- Casos de um lado só medem um lado só, como a tabela de Marina mostrou. Reserve casos para quando o sistema deve agir e para quando não deve.
- Rótulo errado vira ruído. A Anthropic conta que o Opus 4.5 marcou 42% num teste até um pesquisador achar correção rígida demais e tarefas ambíguas, [[28]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) e que, depois de corrigir os erros e usar uma estrutura de execução menos restritiva, a nota subiu para 95%. [[36]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Leia o registro completo das execuções que falharam para saber se o agente errou ou se o corretor rejeitou uma resposta válida. [[29]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Se Marina tivesse escrito `[]` em vez de `["4821"]` no g15, as duas versões seriam punidas por uma resposta certa.
- Um conjunto em que tudo passa deixa de medir melhoria. A Anthropic observa que uma eval em 100% ainda acusa regressões, mas não dá sinal de progresso. [[30]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Quando os 16 de Marina passarem, é hora de acrescentar casos mais difíceis, sem apagar os antigos.
- O corretor só vê o que mede. Com o resultado esperado em forma de lista de chamados, nada acusa uma data errada na resposta. O resultado esperado nem sempre é uma lista exata: pode ser um valor exato, campos rotulados, uma resposta de referência ou uma lista de critérios por escrito, [[31]](https://theaiengineering.com/glossary/golden-dataset) e aí entra um modelo como juiz, assunto do card de LLM-as-judge.
- Um golden set não compara modelos de uso geral nem substitui testar com usuários. Hamel separa as avaliações do produto, feitas sobre as tarefas dos seus usuários, dos *benchmarks* gerais de modelos, [[32]](https://hamel.dev/blog/posts/evals/) e diz que costuma rodar os testes automáticos a cada alteração de código e os testes A/B, o nível mais caro, só depois de mudanças grandes no produto. [[33]](https://hamel.dev/blog/posts/evals/)
- Não espere ter centenas de casos para começar: a Anthropic observa que as avaliações ficam mais difíceis de montar quanto mais se espera, porque aí é preciso deduzir os critérios de sucesso de um sistema que já está no ar. [[34]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Os resultados do experimento valem para um modelo pequeno, em português, com duas tools e 16 casos escritos pelo autor deste doc, não por clientes. Com outro modelo, outros casos ou um prompt de sistema diferente, os números mudam.

## Termos Novos

- **Golden set** — conjunto fixo de casos de teste, cada um com a entrada que o sistema deve tratar e o resultado esperado conferido por quem conhece o assunto, rodado antes e depois de cada mudança.
- **Caso de teste** — um teste isolado, com entradas definidas e critérios de sucesso.
- **Eval** — avaliação: dar uma entrada ao sistema e aplicar uma lógica de correção à saída para medir o sucesso.
- **Corretor** — lógica (código, modelo ou pessoa) que dá nota a algum aspecto do desempenho do sistema em um caso.
- **Estado final** — o que de fato existe no ambiente ao fim da execução, como os chamados abertos, em oposição ao que o assistente escreveu.
- **Regressão** — mudança que faz parar de funcionar algo que funcionava.
- **Taxa de aprovação** — fração dos casos do conjunto em que o corretor deu "passou".
- **SHA-256** — impressão digital de um arquivo: uma sequência de 64 caracteres calculada a partir do conteúdo, que muda se qualquer caractere do arquivo mudar.

## Quiz

1. *Pergunta (decisão):* Marina vê 10 de 16 casos aprovados na versão 1 e 11 de 16 na versão 2. Ela deve publicar a versão 2 só porque a taxa de aprovação é maior?
   *Resposta:* Não. A diferença é de um único caso, e a Anthropic diz que não aceita notas de eval no valor de face antes de alguém olhar os detalhes. [[17]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) Nos detalhes, três casos foram corrigidos (g03, g06, g11) e dois quebraram (g02, g14), e os cinco que ainda falham têm a mesma cara: nenhum chamado foi aberto para o 6120. A decisão é de produto: Marina precisa decidir se um chamado a mais, para um pedido que não precisava, custa menos do que um cliente com pedido atrasado sem chamado. Hamel lembra que a taxa de aprovação aceitável depende das falhas que o time tolera. [[18]](https://hamel.dev/blog/posts/evals/)
2. *Pergunta (armadilha):* No g16, a versão 1 respondeu "eu abriu um chamado para a equipe de suporte", mas nenhum chamado foi aberto. Por que o corretor de Marina não se deixa enganar, e que limite esse desenho tem?
   *Resposta:* O corretor olha o estado final, isto é, os chamados que de fato existem ao fim da execução, e não o que o assistente escreveu; um corretor que lesse só o texto aprovaria o g16. [[12]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) O limite é que o corretor só enxerga o que mede: no mesmo g16 a versão 1 deu uma data de entrega errada para o 4821, e nada acusa isso. Avaliar o texto exige outro tipo de corretor, assunto do card de LLM-as-judge.
3. *Pergunta (número):* Nos 16 casos, 7 esperam chamado e 9 esperam nenhum. Qual foi o desempenho de cada versão em cada grupo, e o que mostraria um conjunto só com g02 e g14?
   *Resposta:* A versão 1 acertou 4 de 7 nos casos com chamado devido e 6 de 9 nos casos sem chamado; a versão 2 acertou 2 de 7 e 9 de 9. Um conjunto só com g02 e g14 daria 2 de 2 para a versão 1 e 0 de 2 para a versão 2, e um conjunto só com g03, g06 e g11 mostraria o contrário. Por isso a Anthropic recomenda casos em que o comportamento deve ocorrer e casos em que não deve: avaliações de um lado só levam a otimizações de um lado só. [[15]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) O doc não diz quantos casos bastam além de citar 20 a 50 tarefas como um bom começo. [[19]](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

## Referências

1. The AI Engineering. *What is a golden dataset in LLM evaluation?*, seção Definition. https://theaiengineering.com/glossary/golden-dataset (acesso em 2026-12-14).
2. Anthropic. *Demystifying evals for AI agents*, seção The structure of an evaluation. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
3. Anthropic. *Demystifying evals for AI agents*, seção The structure of an evaluation. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
4. Anthropic. *Demystifying evals for AI agents*, seção The structure of an evaluation. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
5. The AI Engineering. *What is a golden dataset in LLM evaluation?*, seção How a golden dataset is built. https://theaiengineering.com/glossary/golden-dataset (acesso em 2026-12-14).
6. Hamel Husain. *Your AI Product Needs Evals*, seção Motivation. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).
7. OpenAI. *Evaluation best practices*, seção Evals tips (Anti-patterns). https://developers.openai.com/api/docs/guides/evaluation-best-practices (acesso em 2026-12-14).
8. Hamel Husain. *Your AI Product Needs Evals*, seção Case Study: Lucy. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).
9. Anthropic. *Demystifying evals for AI agents*, seção Why build evaluations?. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
10. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 2. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
11. Anthropic. *Demystifying evals for AI agents*, seção Why build evaluations?. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
12. Anthropic. *Demystifying evals for AI agents*, seção The structure of an evaluation (outcome). https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
13. Anthropic. *Define success criteria and build evaluations*, seção Grade your evaluations. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (acesso em 2026-12-14).
14. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 5. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
15. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 3. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
16. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 1. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
17. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 7. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
18. Hamel Husain. *Your AI Product Needs Evals*, seção Level 1: Unit Tests, Step 2. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).
19. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 0. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
20. OpenAI. *Evaluation best practices*, seção Design your eval process (dados de teste). https://developers.openai.com/api/docs/guides/evaluation-best-practices (acesso em 2026-12-14).
21. Anthropic. *Demystifying evals for AI agents*, seção Capability vs. regression evals. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
22. Anthropic. *Demystifying evals for AI agents*, seção Capability vs. regression evals. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
23. The AI Engineering. *What is a golden dataset in LLM evaluation?*, seção How a golden dataset is built. https://theaiengineering.com/glossary/golden-dataset (acesso em 2026-12-14).
24. Anthropic. *Demystifying evals for AI agents*, seção The structure of an evaluation. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
25. Hamel Husain. *Your AI Product Needs Evals*, seção Level 1: Unit Tests, Step 1. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).
26. OpenAI. *Evaluation best practices*, seção Design your eval process (Continuously evaluate). https://developers.openai.com/api/docs/guides/evaluation-best-practices (acesso em 2026-12-14).
27. The AI Engineering. *What is a golden dataset in LLM evaluation?*, seção Why golden datasets go stale. https://theaiengineering.com/glossary/golden-dataset (acesso em 2026-12-14).
28. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 5. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
29. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 6. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
30. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 7. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
31. The AI Engineering. *What is a golden dataset in LLM evaluation?*, seção Definition. https://theaiengineering.com/glossary/golden-dataset (acesso em 2026-12-14).
32. Hamel Husain. *Your AI Product Needs Evals*, seção Motivation. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).
33. Hamel Husain. *Your AI Product Needs Evals*, seção The Types Of Evaluation. https://hamel.dev/blog/posts/evals/ (acesso em 2026-12-14).
34. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 0. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
35. OpenAI. *Evaluation best practices*, seção Evals tips (Anti-patterns). https://developers.openai.com/api/docs/guides/evaluation-best-practices (acesso em 2026-12-14).
36. Anthropic. *Demystifying evals for AI agents*, seção Going from zero to one, Step 5 (CORE-Bench). https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (acesso em 2026-12-14).
