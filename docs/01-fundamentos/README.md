# 01 · Fundamentos

Como o texto vira entrada e saída de um modelo: tokens, janela de contexto, amostragem, prompts, alucinação e embeddings. É a base que explica custo, limites e comportamento de qualquer sistema com LLM.

![Mapa do módulo Fundamentos](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Tokens](tokens/README.md) | R1 | verificado | Unidade em que o modelo lê, gera e cobra texto. Entender tokens explica custo, limites e por que o mesmo texto 'pesa' diferente em cada modelo. |
| [Temperatura e top-p](temperatura-e-top-p/README.md) | R1 | diagrama ok | Os dois controles do sorteio do próximo token: a temperatura reformata as probabilidades e o top-p corta a cauda improvável. Explicam por que a mesma pergunta pode dar respostas diferentes. |
| Prompting | R2 | a fazer | — |
| Fine-tuning | R3 | a fazer | — |
| Janela de contexto | R2 | a fazer | — |
| Alucinação | R2 | a fazer | — |
| Structured output | R2 | a fazer | — |
| Embeddings | R1 | a fazer | — |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

Os dois primeiros conceitos cobrem as duas pontas do mesmo passo do modelo. [Tokens](tokens/README.md) responde à pergunta de custo e de limite: o texto vira uma lista de ids, e o tamanho dessa lista, medido com o tokenizador do modelo, é o que a API conta e cobra. [Temperatura e top-p](temperatura-e-top-p/README.md) entra depois, quando o modelo já deu uma pontuação a cada token possível e falta escolher um deles: os dois controles moldam esse sorteio e explicam por que a mesma pergunta pode ter respostas diferentes. Em conjunto, dizem quanto um texto pesa e quão previsível é o que volta. Os conceitos seguintes partem daqui: a temperatura e o top-p são pré-requisitos de Alucinação, e os tokens são a base de Janela de contexto, Prompting e Embeddings.
