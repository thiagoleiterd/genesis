---
status: verificado
etapas_criticas: [prompt, dados, treino, adaptador, avaliação]
resumo_modulo: "Continuar o treino de um modelo com exemplos da sua tarefa para mudar o comportamento dele. Útil para formato, tom e regras estáveis; fatos que mudam pedem novo treino a cada mudança, e só vale depois de prompt e avaliação."
revisar_em: 2027-06-10
---

# Fine-tuning

## Definição

O **fine-tuning** (ajuste fino) é pegar um **modelo base**, isto é, um modelo de linguagem já treinado e ainda não especializado, e fornecer exemplos das entradas e saídas esperadas na sua tarefa para obter um modelo que se sai melhor nela. [[1]](https://developers.openai.com/api/docs/guides/model-optimization) O que muda são os **pesos**, os números aprendidos (também chamados de parâmetros) que determinam o comportamento do modelo. É isso que o separa do [prompt](../prompting/README.md): o prompt só muda o que o modelo recebe a cada chamada, e o fine-tuning muda o próprio modelo.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), deixou o classificador de tickets com o prompt v2 do card de [prompting](../prompting/README.md): 37 de 40 filas certas, com 219 tokens de instrução enviados em toda chamada. Os erros que sobraram eram sempre os mesmos, os tickets que pedem cancelamento *e* dinheiro de volta, apesar de a regra de desempate estar escrita no prompt. Para um lote de 1 milhão de tickets, são 219 milhões de tokens só de instrução. Marina se pergunta se dá para ensinar a regra ao modelo, em vez de repeti-la a cada chamada.

Ela escreve 104 exemplos de treino (ticket e fila certa, nenhum igual aos 40 do conjunto de teste do card anterior), incluindo de propósito casos do mesmo tipo dos ambíguos: cancelar e pedir reembolso, cancelar um pedido atrasado, cancelar sem querer dinheiro de volta. Em vez de treinar o modelo inteiro, ela usa uma técnica leve, o **LoRA**, com a biblioteca `peft`. O experimento foi executado em 2026-12-12 com o mesmo `Qwen2.5-1.5B-Instruct` do card de prompting (Python 3.12.3, `torch` 2.15.0, `transformers` 5.27.1 e `peft` 0.22.0, na CPU):

```python
from peft import LoraConfig, get_peft_model

# 104 pares (ticket, fila certa); nenhum texto repete os 40 tickets de teste
treino = [
    ('Quero cancelar meu plano e receber o dinheiro de volta do mês.', 'reembolso'),
    ('Cancelem meu pedido, ele não chega há duas semanas.', 'entrega'),
    # ...
]

cfg = LoraConfig(
    r=8,
    lora_alpha=16,
    lora_dropout=0.05,
    target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj'],
    task_type='CAUSAL_LM',
)
modelo = get_peft_model(modelo_base, cfg)
print(modelo.get_nb_trainable_parameters())  # (2179072, 1545893376)

# 3 épocas, lotes de 8 exemplos, otimizador AdamW com taxa de aprendizado 2e-4 (o tamanho do passo de atualização);
# o erro só conta os tokens da resposta
```

O treino levou 39 passos (3 passadas completas pelos 104 exemplos, cada uma chamada de **época**) e 892 segundos (cerca de 15 minutos) na CPU. Dos 1.545.893.376 parâmetros do modelo, só 2.179.072 (0,141%) foram treinados, e o resultado ficou num arquivo de 8.745.704 bytes (cerca de 8,3 MiB). Marina mediu o modelo ajustado nos mesmos 40 tickets de teste, com uma entrada mínima, só `Ticket: ...`, sem nenhuma instrução. Para comparar, a tabela repete os números do card de prompting e acrescenta o mesmo modelo sem o adaptador, com a mesma entrada mínima:

| Configuração | Instrução por chamada (tokens) | Respondeu só o rótulo | Fila certa |
| --- | --- | --- | --- |
| Modelo base, só `Ticket: ...` | 3 | 0 de 40 | 5 de 40 |
| Prompt v2 (card de prompting) | 219 | 39 de 40 | 37 de 40 |
| Prompt v3b (card de prompting) | 328 | 40 de 40 | 36 de 40 |
| Modelo com o adaptador LoRA, só `Ticket: ...` | 3 | 40 de 40 | 39 de 40 |

O ajuste acertou o formato nas 40 respostas e errou só um ticket ("Quero cancelar o pedido porque ele está atrasado há 10 dias", que classificou como `cancelamento`, mesmo com quatro exemplos parecidos no treino). Os dois tickets de cancelamento com reembolso, que o prompt não conseguia acertar, passaram a sair certos. Marina fica com três perguntas: o que mudou dentro do modelo, por que treinar só 0,14% dos parâmetros bastou e se isso quer dizer que fine-tuning é sempre o melhor caminho.

## Como Funciona na Prática

Um modelo base chega de um pré-treino em larga escala com dados de domínio geral. [[27]](https://arxiv.org/html/2106.09685) No fine-tuning, ele é adaptado com um conjunto menor e específico, o **conjunto de treino**: pares de uma entrada e da saída correta. Uma das variantes, o **ajuste fino supervisionado** (*supervised fine-tuning*, SFT), é exatamente isso: dar exemplos de respostas corretas para os prompts e deixar o modelo se ajustar a eles. [[8]](https://developers.openai.com/api/docs/guides/model-optimization) Na OpenAI, o arquivo é um JSONL, com uma estrutura JSON completa por linha, [[9]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) e o mínimo aceito é de 10 exemplos, [[10]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) embora a recomendação seja começar com 50 demonstrações bem feitas e avaliar o resultado. [[11]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) Se 50 exemplos não mudarem nada, o conselho é repensar a tarefa ou o prompt antes de juntar mais dados. [[12]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) Marina usou 104, escritos por ela. O formato do experimento (uma lista de pares) é só uma simplificação do mesmo dado.

Treinar o modelo inteiro fica menos viável à medida que os modelos crescem, [[28]](https://arxiv.org/html/2106.09685) e é aqui que entra a segunda pergunta. No fine-tuning completo, todos os parâmetros são retreinados, [[2]](https://arxiv.org/html/2106.09685) e o resultado é um modelo novo com tantos parâmetros quanto o original: um problema de implantação para modelos grandes, porque cada tarefa exigiria uma cópia inteira. [[3]](https://arxiv.org/html/2106.09685) A família **PEFT** (*parameter-efficient fine-tuning*, ajuste eficiente em parâmetros) responde a isso treinando só uma pequena quantidade de parâmetros extras, com desempenho comparável ao do modelo totalmente ajustado, segundo a documentação da biblioteca. [[14]](https://huggingface.co/docs/peft/index) [[15]](https://huggingface.co/docs/peft/index) O **LoRA**, o método que Marina usou, congela os pesos do modelo base e injeta em cada camada do Transformer (a arquitetura de rede neural desses modelos de linguagem) um par de matrizes pequenas e treináveis. [[16]](https://arxiv.org/html/2106.09685) Depois do treino, elas podem ser fundidas aos pesos congelados. [[19]](https://arxiv.org/html/2106.09685) O `r` do código (8, no exemplo) define o tamanho dessas matrizes. Só essas matrizes recebem treino, o que explica os 0,141% de parâmetros treináveis. Por que treinar tão pouco pode bastar? A hipótese dos autores é que a mudança nos pesos durante a adaptação tem um "posto intrínseco" baixo, ou seja, cabe em matrizes pequenas como essas. [[29]](https://arxiv.org/html/2106.09685) É uma hipótese do paper, e o experimento de Marina não a testa: ele só mostra que, nesse caso, o resultado ficou bom. No modelo GPT-3 de 175 bilhões de parâmetros, os autores reportam redução de 10.000 vezes nos parâmetros treináveis e de 3 vezes na memória de GPU, em comparação com o ajuste completo com Adam (o algoritmo de otimização que atualiza os pesos). [[17]](https://arxiv.org/html/2106.09685) O paper também afirma qualidade igual ou melhor que a do ajuste completo nos modelos que testou, [[20]](https://arxiv.org/html/2106.09685) mas isso foi medido em outros modelos e tarefas, e o experimento de Marina é pequeno demais para confirmar ou contradizer.

O resultado do treino é o **adaptador**: o arquivo de 8,3 MiB com as matrizes aprendidas, que sozinho não faz nada e precisa do modelo base ao lado. Como o modelo base fica intacto, dá para trocar de tarefa trocando só as matrizes, [[18]](https://arxiv.org/html/2106.09685) e, na hora de servir, as matrizes podem ser fundidas aos pesos sem custo extra de latência. [[19]](https://arxiv.org/html/2106.09685) A prova do efeito está na tabela: com a mesma entrada mínima, o modelo sem o adaptador não respondeu no formato nenhuma vez (0 de 40), e com o adaptador respondeu sempre (40 de 40). A regra de desempate, que o prompt repetia a cada chamada sem ser seguida, agora vive nos pesos.

Isso responde à pergunta de custo. A documentação da OpenAI lista como vantagens poder usar prompts mais curtos, o que reduz o custo de tokens em escala e pode diminuir a latência, [[4]](https://developers.openai.com/api/docs/guides/model-optimization) treinar um modelo menor, mais barato e mais rápido para uma tarefa específica [[5]](https://developers.openai.com/api/docs/guides/model-optimization) e fornecer mais exemplos do que caberiam na janela de contexto de uma só requisição. [[6]](https://developers.openai.com/api/docs/guides/model-optimization) A mesma página diz que o fine-tuning pode fazer o modelo formatar as respostas de modo consistente e lidar com entradas novas. [[7]](https://developers.openai.com/api/docs/guides/model-optimization) No cenário de Marina, a instrução por chamada caiu de 219 para 3 tokens: em 1 milhão de tickets são cerca de 3 milhões de tokens contra 219 milhões (conta linear, só a ordem de grandeza, sem contar o ticket nem a resposta). O preço de treinar e de usar um modelo ajustado tem página própria de preços na OpenAI, que vale consultar. [[23]](https://developers.openai.com/api/docs/guides/model-optimization)

## Diagrama

![O ciclo do fine-tuning: o prompt que não resolve gera casos de falha, que viram dados de treino; o treino LoRA congela o modelo base e produz um adaptador, que é medido no conjunto de teste e depende do modelo base e não acompanha fatos que mudam](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue o caminho que Marina percorreu, da esquerda para a direita:

- *Prompt (baseline):* o ponto de partida medido (prompt v2, 37 de 40 filas certas, 219 tokens de instrução); os casos em que ele falha dizem o que ensinar.
- *Dados de treino:* os 104 pares de ticket e fila, com nenhum ticket de teste entre eles.
- *Treino LoRA:* o modelo base fica congelado (caixa azul acima) e só as matrizes A e B aprendem, por 3 épocas.
- *Adaptador:* o arquivo pequeno que sai do treino (cerca de 8,3 MiB); sozinho ele não responde nada, só altera o modelo base ao qual é somado.
- *Avaliação:* os mesmos 40 tickets do prompting, agora sem instrução alguma no prompt (39 de 40 filas certas).
- *Riscos (caixas vermelhas):* o adaptador só vale para o modelo base em que foi treinado, e um fato que muda depois do treino não chega ao modelo sem novo treino (para fatos atuais, a informação vai no prompt).

## Trade-offs e Armadilhas Comuns

Fine-tuning não é o próximo passo automático depois do prompt. Cinco cuidados valem anotação para o classificador de Marina.

- A ordem importa. O prompt pode ser tudo de que o caso precisa, [[21]](https://developers.openai.com/api/docs/guides/model-optimization) e a própria documentação manda investir em fine-tuning só depois de montar as avaliações, porque é preciso um jeito confiável de saber se o modelo ajustado é melhor que o base. [[13]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) Marina só chegou aqui porque tinha o conjunto de teste do card de prompting, um erro persistente e um custo de tokens que podia medir.
- Fatos que mudam pedem novo treino. A documentação da OpenAI cita dados atuais e de bases privadas como contexto a incluir no prompt. [[22]](https://developers.openai.com/api/docs/guides/model-optimization) O que foi treinado só muda com um novo treino, ao passo que uma frase do prompt muda na próxima chamada. Se a regra de desempate da loja mudar, Marina precisa refazer os exemplos e treinar de novo.
- O resultado do experimento é otimista. Os exemplos de treino e de teste foram escritos pela mesma pessoa, com casos do mesmo tipo de propósito, o conjunto de teste tem 40 tickets (cada um vale 2,5 pontos percentuais), e houve uma única execução de treino, sem ajuste dos hiperparâmetros (as escolhas do treino, como a taxa de aprendizado e o número de épocas). Com tickets reais de clientes, que variam muito mais, o acerto de 39 de 40 provavelmente seria menor. A saída é um conjunto de teste retirado do tráfego real, que o treino nunca viu.
- Custo inicial e trabalho de dados. Foram 104 exemplos escritos à mão e cerca de 15 minutos de CPU para um modelo de 1,5 bilhão de parâmetros, mas o trabalho de escrever e conferir os exemplos também entra na conta. Vale a pena quando o volume é grande o bastante para a economia de tokens e de latência compensar esse investimento.
- Dependência do modelo base e do fornecedor. O adaptador é fundido aos pesos do modelo base, [[19]](https://arxiv.org/html/2106.09685) então, por dedução, só serve ao modelo em que foi treinado, e, num fornecedor hospedado, o modelo ajustado vive enquanto o base existir: a OpenAI informa que está desativando a plataforma de fine-tuning, que clientes elegíveis podem criar novos treinos até 15 de dezembro de 2026, desde que o modelo base ainda esteja disponível, [[24]](https://developers.openai.com/api/docs/guides/model-optimization) que os modelos ajustados continuam disponíveis para inferência até o modelo base ser desativado [[25]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) e que, para dois dos modelos base, isso acontece em 14 de janeiro de 2027. [[26]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) Essas datas são específicas desse fornecedor e podem mudar; com pesos abertos e LoRA, como no experimento, o risco é outro (hospedar o modelo por conta própria).

## Termos Novos

- **Fine-tuning** — continuar o treinamento de um modelo já pré-treinado com exemplos da sua tarefa, o que muda os pesos dele.
- **Modelo base** — modelo de linguagem já pré-treinado em muito texto, antes de ser especializado numa tarefa.
- **Pesos** — números aprendidos (os parâmetros) que determinam o comportamento do modelo.
- **Conjunto de treino** — pares de entrada e saída correta usados para ajustar o modelo.
- **Ajuste fino supervisionado** — fine-tuning feito com exemplos de respostas corretas para cada entrada (SFT, do inglês *supervised fine-tuning*).
- **Época** — uma passada completa do treino por todos os exemplos do conjunto de treino.
- **PEFT** — família de técnicas de fine-tuning que treina só uma pequena parte de parâmetros, em vez do modelo todo (*parameter-efficient fine-tuning*).
- **LoRA** — método de PEFT que congela os pesos do modelo e treina um par de matrizes pequenas por camada, cujo produto é somado aos pesos originais (*low-rank adaptation*).
- **Adaptador** — arquivo com as matrizes pequenas aprendidas pelo LoRA, que só funciona junto com o modelo base em que foi treinado.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina quer cortar o custo de tokens de instrução de um lote de 1 milhão de tickets, e o prompt v2 dela já acerta 37 de 40 filas. Ela deve partir direto para o fine-tuning? O que ela precisa ter antes e o que o fine-tuning troca por essa economia?

   *Resposta:* Não "direto": a ordem é prompt, avaliação e só então fine-tuning. O prompt pode ser tudo de que o caso precisa, [[21]](https://developers.openai.com/api/docs/guides/model-optimization) e a documentação da OpenAI manda investir em fine-tuning só depois de montar as avaliações, para saber se o modelo ajustado é melhor que o base. [[13]](https://developers.openai.com/api/docs/guides/supervised-fine-tuning) Marina já cumpria isso: tinha o conjunto de teste de 40 tickets, um erro persistente (cancelamento com reembolso) e um custo que podia medir, 219 tokens de instrução por chamada, ou cerca de 219 milhões de tokens no lote contra cerca de 3 milhões com o adaptador. O que ela paga por isso é o trabalho de escrever e conferir 104 exemplos, cerca de 15 minutos de CPU de treino e a dependência do modelo base. Com 1 milhão de tickets, a economia compensa; com poucos tickets, provavelmente não.

2. *Pergunta (falha ou armadilha):* No mês que vem, a loja muda a regra de desempate entre cancelamento e reembolso. O que Marina precisa fazer em cada abordagem, a do prompt v2 e a do modelo com o adaptador LoRA, e por quê?

   *Resposta:* No prompt, basta editar a frase da regra, que vale já na próxima chamada. No modelo com adaptador, a regra está nos pesos que o treino ajustou, então só muda com um novo treino: Marina precisa refazer os exemplos que seguem a regra antiga e treinar de novo (no experimento, 39 passos e cerca de 15 minutos de CPU, fora o trabalho de escrever e conferir os exemplos). A mesma lógica vale para informação atual: a OpenAI cita dados atuais e de bases privadas como contexto a incluir no prompt. [[22]](https://developers.openai.com/api/docs/guides/model-optimization) Se as regras mudam com frequência, essa manutenção pesa contra o fine-tuning, e o doc não dá um limite numérico de frequência.

3. *Pergunta (número, limite ou caso novo):* No experimento, só 2.179.072 de 1.545.893.376 parâmetros foram treinados. Que fração é essa, por que treinar tão pouco pode bastar, e o que o arquivo de cerca de 8,3 MiB consegue e não consegue fazer sozinho?

   *Resposta:* É 0,141% dos parâmetros. O LoRA congela os pesos do modelo base e treina só um par de matrizes pequenas por camada. [[16]](https://arxiv.org/html/2106.09685) A hipótese dos autores para isso bastar é que a mudança nos pesos durante a adaptação cabe em matrizes pequenas. [[29]](https://arxiv.org/html/2106.09685) É uma hipótese do paper, e o experimento de Marina só mostra que, nesse caso, o resultado ficou bom (39 de 40 filas certas). No GPT-3 de 175 bilhões de parâmetros, os autores reportam 10.000 vezes menos parâmetros treináveis e 3 vezes menos memória de GPU. [[17]](https://arxiv.org/html/2106.09685) O arquivo sozinho não responde nada: precisa do modelo base ao lado, e por dedução só serve ao modelo em que foi treinado. Com ele dá para trocar de tarefa trocando só as matrizes [[18]](https://arxiv.org/html/2106.09685) e fundi-las aos pesos sem custo extra de latência. [[19]](https://arxiv.org/html/2106.09685)

## Referências

1. OpenAI. *Model optimization*, seção Fine-tune a model. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
2. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, Abstract. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
3. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, seção 1 (Introduction), primeiro parágrafo. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
4. OpenAI. *Model optimization*, seção Fine-tune a model, lista de vantagens. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
5. OpenAI. *Model optimization*, seção Fine-tune a model, lista de vantagens. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
6. OpenAI. *Model optimization*, seção Fine-tune a model, lista de vantagens. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
7. OpenAI. *Model optimization*, seção Fine-tune a model, segundo parágrafo. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
8. OpenAI. *Model optimization*, seção Fine-tuning methods (SFT). https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
9. OpenAI. *Supervised fine-tuning*, seção Build your dataset, Formatting your data. https://developers.openai.com/api/docs/guides/supervised-fine-tuning (acesso em 2026-12-12).
10. OpenAI. *Supervised fine-tuning*, seção Build your dataset, Right number of examples. https://developers.openai.com/api/docs/guides/supervised-fine-tuning (acesso em 2026-12-12).
11. OpenAI. *Supervised fine-tuning*, seção Build your dataset, Right number of examples. https://developers.openai.com/api/docs/guides/supervised-fine-tuning (acesso em 2026-12-12).
12. OpenAI. *Supervised fine-tuning*, seção Build your dataset, Right number of examples. https://developers.openai.com/api/docs/guides/supervised-fine-tuning (acesso em 2026-12-12).
13. OpenAI. *Supervised fine-tuning*, seção Overview. https://developers.openai.com/api/docs/guides/supervised-fine-tuning (acesso em 2026-12-12).
14. Hugging Face. *PEFT*, página inicial. https://huggingface.co/docs/peft/index (acesso em 2026-12-12).
15. Hugging Face. *PEFT*, página inicial. https://huggingface.co/docs/peft/index (acesso em 2026-12-12).
16. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, Abstract. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
17. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, Abstract. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
18. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, seção 1 (Introduction), lista de vantagens. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
19. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, seção 1 (Introduction), lista de vantagens. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
20. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, Abstract. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
21. OpenAI. *Model optimization*, seção Write effective prompts. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
22. OpenAI. *Model optimization*, seção Write effective prompts, item Include relevant context. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
23. OpenAI. *Model optimization*, seção Fine-tune a model. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
24. OpenAI. *Model optimization*, seção Fine-tune a model, aviso de abertura. https://developers.openai.com/api/docs/guides/model-optimization (acesso em 2026-12-12).
25. OpenAI. *Supervised fine-tuning*, aviso de abertura (wind-down). https://developers.openai.com/api/docs/guides/supervised-fine-tuning (acesso em 2026-12-12).
26. OpenAI. *Supervised fine-tuning*, aviso de abertura (wind-down). https://developers.openai.com/api/docs/guides/supervised-fine-tuning (acesso em 2026-12-12).
27. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, Abstract. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
28. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, Abstract. https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
29. Hu, E. J. et al. *LoRA: Low-Rank Adaptation of Large Language Models*, seção 1 (Introduction). https://arxiv.org/html/2106.09685 (acesso em 2026-12-12).
