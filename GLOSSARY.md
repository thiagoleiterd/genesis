# Glossário

> Arquivo gerado por `make build` a partir da seção Termos Novos de cada doc. Não edite à mão.


## A

- **Amostragem** — Passo em que o modelo sorteia o próximo token de acordo com as probabilidades que calculou, em vez de pegar sempre o mais provável. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## B

- **BPE** — *byte pair encoding*: algoritmo que monta o vocabulário juntando os pares de símbolos mais frequentes do texto de treino. [tokens](docs/01-fundamentos/tokens/README.md)

## C

- **Cauda** — Conjunto de tokens individualmente improváveis que, somados, acabam pesando demais na distribuição. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## E

- **Encoding** — Nome de um par vocabulário + regras de tokenização, como `cl100k_base` ou `o200k_base`. [tokens](docs/01-fundamentos/tokens/README.md)

## L

- **Logits** — Pontuações brutas que o modelo calcula para cada token, antes de virarem probabilidades. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## S

- **Softmax** — Função que converte os logits em probabilidades que somam 1. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## T

- **Temperatura** — Número que reformata as probabilidades antes do sorteio: valores baixos concentram a escolha nos tokens mais prováveis. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Token** — Pedaço de texto (palavra, subpalavra ou símbolo) que o modelo lê e gera, e que a API conta e cobra. [tokens](docs/01-fundamentos/tokens/README.md)
- **Tokenizador** — Programa que converte texto em uma lista de ids de tokens e converte de volta. [tokens](docs/01-fundamentos/tokens/README.md)
- **Top-p** — Limiar de probabilidade acumulada: só os tokens mais prováveis cuja soma alcança o limiar entram no sorteio. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)

## V

- **Vocabulário** — Tabela fixa de todos os tokens que um tokenizador conhece, cada um com seu id numérico. [tokens](docs/01-fundamentos/tokens/README.md)
