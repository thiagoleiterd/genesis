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
| Alucinação | R2 | a fazer | — |
| Structured output | R2 | a fazer | — |
| [Embeddings](embeddings/README.md) | R1 | verificado | Como um texto vira um vetor de números em que o significado vira distância, e por que isso permite achar 'encerrar plano' quando a pessoa busca 'cancelar assinatura'. Explica similaridade de cosseno, limite de entrada e por que o vizinho mais próximo nem sempre é a resposta certa. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

Os dois primeiros conceitos cobrem as duas pontas do mesmo passo do modelo. [Tokens](tokens/README.md) responde à pergunta de custo e de limite: o texto vira uma lista de ids, e o tamanho dessa lista, medido com o tokenizador do modelo, é o que a API conta e cobra. [Temperatura e top-p](temperatura-e-top-p/README.md) entra depois, quando o modelo já deu uma pontuação a cada token possível e falta escolher um deles: os dois controles moldam esse sorteio e explicam por que a mesma pergunta pode ter respostas diferentes. Em conjunto, dizem quanto um texto pesa e quão previsível é o que volta. [Prompting](prompting/README.md) é o lado de quem escreve: o prompt é a especificação que o modelo recebe (e que também é paga em tokens a cada chamada), e o que o doc defende é medir cada ajuste num conjunto de teste, porque a saída de um modelo varia e a sensação de que um texto ficou melhor engana. [Fine-tuning](fine-tuning/README.md) é o passo seguinte quando o prompt já foi medido e ainda não basta: em vez de reescrever a instrução, treina-se um adaptador pequeno (LoRA) com exemplos, o que tira a instrução do prompt e deixa o modelo base como está, ao custo de dados, de um treino a repetir quando o modelo ou os fatos mudam e de uma dependência do modelo base. [Embeddings](embeddings/README.md) muda de assunto: em vez de gerar texto, o modelo lê um texto (também em tokens) e devolve um vetor de números em que o significado vira distância, o que permite achar o artigo "encerrar plano" quando o cliente busca "cancelar assinatura". É o conceito que sustenta a busca semântica do módulo de RAG, e traz o mesmo cuidado dos anteriores: o limite de entrada corta o texto em silêncio e o vizinho mais próximo nem sempre é a resposta certa, então a qualidade também precisa ser medida. [Janela de contexto](janela-de-contexto/README.md) volta aos tokens para responder a uma pergunta de limite: tudo o que o modelo sabe numa chamada (prompt de sistema, documentos, histórico e a própria resposta) divide o mesmo espaço em tokens, e como o histórico é reenviado a cada turno, uma conversa de 391 tokens do exemplo custou 6.688 tokens processados em oito turnos. O doc mostra o que fazer quando a conversa deixa de caber (descartar o antigo pode apagar o fato que importa; resumir é uma saída) e por que caber não basta, já que o modelo usa pior o que está no meio de um contexto longo. Os conceitos seguintes partem daqui: a janela de contexto e a temperatura com o top-p são pré-requisitos de Alucinação, e o prompting também abre caminho para Structured output.
