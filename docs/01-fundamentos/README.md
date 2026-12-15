# 01 · Fundamentos

Como o texto vira entrada e saída de um modelo: tokens, janela de contexto, amostragem, prompts, alucinação e embeddings. É a base que explica custo, limites e comportamento de qualquer sistema com LLM.

![Mapa do módulo Fundamentos](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Tokens](tokens/README.md) | R1 | verificado | Unidade em que o modelo lê, gera e cobra texto. Entender tokens explica custo, limites e por que o mesmo texto 'pesa' diferente em cada modelo. |
| [Temperatura e top-p](temperatura-e-top-p/README.md) | R1 | verificado | Os dois controles do sorteio do próximo token: a temperatura reformata as probabilidades e o top-p corta a cauda improvável. Explicam por que a mesma pergunta pode dar respostas diferentes. |
| [Prompting](prompting/README.md) | R2 | verificado | O prompt como especificação da tarefa: papel, contexto, exemplos e formato da resposta. Explica por que pedido vago gera resposta vaga e por que cada ajuste precisa ser medido, não sentido. |
| [Fine-tuning](fine-tuning/README.md) | R3 | verificado | Continuar o treino de um modelo com exemplos da sua tarefa para mudar o comportamento dele. Útil para formato, tom e regras estáveis; fatos que mudam pedem novo treino a cada mudança, e só vale depois de prompt e avaliação. |
| [Janela de contexto](janela-de-contexto/README.md) | R2 | verificado | Tudo o que o modelo sabe numa chamada é o que está na janela: instruções, documentos, histórico e a própria resposta. Ela é finita, cresce a cada turno e perde qualidade antes de encher quando o que importa fica no meio de muito texto. |
| [Alucinação](alucinacao/README.md) | R2 | verificado | Por que o modelo responde com algo plausível e falso quando não tem a informação: o treino e o placar de avaliação premiam o chute. Mostra o que reduz o problema (dar a fonte, permitir 'não sei', exigir citação e conferi-la) e por que nenhuma técnica o elimina. |
| [Structured output](structured-output/README.md) | R2 | verificado | Como fazer o modelo devolver JSON que o código consegue ler, sem depender de pedir com jeito: o schema descreve a forma e a decodificação restrita impede respostas fora dela. Garante a forma, não a verdade, e ainda exige validar, tratar recusas e respostas cortadas. |
| [Embeddings](embeddings/README.md) | R1 | verificado | Como um texto vira um vetor de números em que o significado vira distância, e por que isso permite achar 'encerrar plano' quando a pessoa busca 'cancelar assinatura'. Explica similaridade de cosseno, limite de entrada e por que o vizinho mais próximo nem sempre é a resposta certa. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

Os dois primeiros conceitos cobrem as duas pontas do mesmo passo do modelo. [Tokens](tokens/README.md) responde à pergunta de custo e de limite: o texto vira uma lista de ids, e o tamanho dessa lista, medido com o tokenizador do modelo, é o que a API conta e cobra. [Temperatura e top-p](temperatura-e-top-p/README.md) entra depois, quando o modelo já deu uma pontuação a cada token possível e falta escolher um deles: os dois controles moldam esse sorteio e explicam por que a mesma pergunta pode ter respostas diferentes. Em conjunto, dizem quanto um texto pesa e quão previsível é o que volta.

[Prompting](prompting/README.md) é o lado de quem escreve: o prompt é a especificação que o modelo recebe (e que também é paga em tokens a cada chamada), e o que o doc defende é medir cada ajuste num conjunto de teste, porque a saída de um modelo varia e a sensação de que um texto ficou melhor engana.

[Fine-tuning](fine-tuning/README.md) é o passo seguinte quando o prompt já foi medido e ainda não basta: em vez de reescrever a instrução, treina-se um adaptador pequeno (LoRA) com exemplos, o que tira a instrução do prompt e deixa o modelo base como está, ao custo de dados, de um treino a repetir quando o modelo ou os fatos mudam e de uma dependência do modelo base.

[Embeddings](embeddings/README.md) muda de assunto: em vez de gerar texto, o modelo lê um texto (também em tokens) e devolve um vetor de números em que o significado vira distância, o que permite achar o artigo "encerrar plano" quando o cliente busca "cancelar assinatura". É o conceito que sustenta a busca semântica do módulo de RAG, e traz o mesmo cuidado dos anteriores: o limite de entrada corta o texto em silêncio e o vizinho mais próximo nem sempre é a resposta certa, então a qualidade também precisa ser medida.

[Janela de contexto](janela-de-contexto/README.md) volta aos tokens para responder a uma pergunta de limite: tudo o que o modelo sabe numa chamada (prompt de sistema, documentos, histórico e a própria resposta) divide o mesmo espaço em tokens, e como o histórico é reenviado a cada turno, uma conversa de 391 tokens do exemplo custou 6.688 tokens processados em oito turnos. O doc mostra o que fazer quando a conversa deixa de caber (descartar o antigo pode apagar o fato que importa; resumir é uma saída) e por que caber não basta, já que o modelo usa pior o que está no meio de um contexto longo.

[Alucinação](alucinacao/README.md) junta o que veio antes: quando a informação não está na janela, o modelo completa com algo plausível, e o doc mostra de onde vem esse comportamento (o pré-treino e os placares que só medem acurácia premiam o chute) e o que o programa controla (dar a fonte no contexto, permitir "não sei", exigir citação e conferi-la). A conta da mini-avaliação mostra o ponto central: o assistente que chuta ganha de 70% a 60% na acurácia e perde de 4 a 6 quando cada erro desconta um ponto. Nenhuma técnica elimina o problema, então o que permite saber se uma mudança ajudou é um conjunto de teste, assunto do card de golden set no módulo de evals.

[Structured output](structured-output/README.md) fecha o módulo no lado de quem consome a resposta: quando o destino é código e não uma pessoa, pedir JSON com jeito no prompt não basta, e o recurso restringe a geração a um schema, o que elimina respostas com prosa em volta, campos faltando e valores fora da lista. O doc mostra o limite com um caso de JSON perfeito e fila errada: a forma passa a ser garantida, a verdade não, então a validação no código, o tratamento de recusas e de respostas cortadas, e o conjunto de teste do prompting continuam necessários. Ele se apoia no prompting, que define a tarefa, e no sorteio dos tokens, que o schema passa a restringir.
