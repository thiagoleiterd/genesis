# Glossário

> Arquivo gerado por `make build` a partir da seção Termos Novos de cada doc. Não edite à mão.


## A

- **Amostragem** — Passo em que o modelo sorteia o próximo token de acordo com as probabilidades que calculou, em vez de pegar sempre o mais provável. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Aprendizado em contexto** — Capacidade do modelo de se adaptar a uma tarefa só com o que está no prompt (instruções e exemplos), sem atualizar seus pesos. [prompting](docs/01-fundamentos/prompting/README.md)

## B

- **BPE** — *byte pair encoding*: algoritmo que monta o vocabulário juntando os pares de símbolos mais frequentes do texto de treino. [tokens](docs/01-fundamentos/tokens/README.md)

## C

- **Cauda** — Conjunto de tokens individualmente improváveis que, somados, acabam pesando demais na distribuição. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Conjunto de teste** — Lista de entradas reais ou realistas, cada uma com a resposta certa marcada à mão, usada para medir se um prompt funciona. [prompting](docs/01-fundamentos/prompting/README.md)

## E

- **Encoding** — Nome de um par vocabulário + regras de tokenização, como `cl100k_base` ou `o200k_base`. [tokens](docs/01-fundamentos/tokens/README.md)

## F

- **Few-shot** — Uso do modelo com alguns exemplos da tarefa dentro do próprio prompt, sem alterar seus pesos. [prompting](docs/01-fundamentos/prompting/README.md)

## L

- **Logits** — Pontuações brutas que o modelo calcula para cada token, antes de virarem probabilidades. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## P

- **Papel** — Frase do prompt que diz quem o modelo deve ser na tarefa, para orientar seu comportamento e tom. [prompting](docs/01-fundamentos/prompting/README.md)
- **Prefill** — Técnica de começar a resposta do modelo por você, dando um trecho inicial para ele continuar. [prompting](docs/01-fundamentos/prompting/README.md)
- **Prompt** — Texto entregue ao modelo para dizer o que fazer; funciona como a especificação da tarefa (instrução, contexto, exemplos e formato da resposta). [prompting](docs/01-fundamentos/prompting/README.md)
- **Prompt de sistema** — Instruções fixas da conversa (papel, regras, formato), enviadas separadas da mensagem do usuário. [prompting](docs/01-fundamentos/prompting/README.md)
- **Prompting** — Prática de escrever e ajustar o prompt até o modelo fazer a tarefa de forma confiável, sem retreinar o modelo. [prompting](docs/01-fundamentos/prompting/README.md)

## S

- **Softmax** — Função que converte os logits em probabilidades que somam 1. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## T

- **Temperatura** — Número que reformata as probabilidades antes do sorteio: valores baixos concentram a escolha nos tokens mais prováveis. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Token** — Pedaço de texto (palavra, subpalavra ou símbolo) que o modelo lê e gera, e que a API conta e cobra. [tokens](docs/01-fundamentos/tokens/README.md)
- **Tokenizador** — Programa que converte texto em uma lista de ids de tokens e converte de volta. [tokens](docs/01-fundamentos/tokens/README.md)
- **Top-p** — Limiar de probabilidade acumulada: só os tokens mais prováveis cuja soma alcança o limiar entram no sorteio. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## V

- **Vocabulário** — Tabela fixa de todos os tokens que um tokenizador conhece, cada um com seu id numérico. [tokens](docs/01-fundamentos/tokens/README.md)

## Z

- **Zero-shot** — Uso do modelo só com uma instrução em linguagem natural, sem nenhum exemplo da tarefa. [prompting](docs/01-fundamentos/prompting/README.md)
