# Glossário

> Arquivo gerado por `make build` a partir da seção Termos Novos de cada doc. Não edite à mão.


## A

- **Abstenção** — O modelo deixar de responder ou dizer que não sabe, em vez de arriscar um palpite. [alucinacao](docs/01-fundamentos/alucinacao/README.md)
- **Adaptador** — Arquivo com as matrizes pequenas aprendidas pelo LoRA, que só funciona junto com o modelo base em que foi treinado. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Agente** — Sistema em que o modelo dirige o próprio processo e o uso de tools, decidindo a cada passo o que fazer em seguida. [agentes](docs/03-agentes/agentes/README.md)
- **Ajuste fino supervisionado** — Fine-tuning feito com exemplos de respostas corretas para cada entrada (SFT, do inglês *supervised fine-tuning*). [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Alucinação** — Afirmação plausível, mas falsa, gerada por um modelo de linguagem, com a forma de uma resposta correta. [alucinacao](docs/01-fundamentos/alucinacao/README.md)
- **Amostragem** — Passo em que o modelo sorteia o próximo token de acordo com as probabilidades que calculou, em vez de pegar sempre o mais provável. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Ancoragem** — Basear a resposta em trechos do texto fornecido (*grounding*), de modo que cada afirmação possa ser conferida na fonte. [alucinacao](docs/01-fundamentos/alucinacao/README.md)
- **Aprendizado em contexto** — Capacidade do modelo de se adaptar a uma tarefa só com o que está no prompt (instruções e exemplos), sem atualizar seus pesos. [prompting](docs/01-fundamentos/prompting/README.md)
- **Argumentos** — Valores que o modelo escolhe para os parâmetros da tool numa tool call. [tool-use](docs/03-agentes/tool-use/README.md)

## B

- **Banco de vetores** — Sistema que guarda vetores junto de metadados, grava de forma durável e responde a buscas por similaridade combináveis com condições sobre os metadados. [vector-database](docs/02-rag/vector-database/README.md)
- **BPE** — *byte pair encoding*: algoritmo que monta o vocabulário juntando os pares de símbolos mais frequentes do texto de treino. [tokens](docs/01-fundamentos/tokens/README.md)
- **Busca aproximada** — Busca (ANN, *approximate nearest neighbors*) que não olha todos os vetores e por isso pode deixar de devolver algum dos vizinhos verdadeiros. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Busca exata** — Busca que compara a pergunta com todos os vetores do índice e sempre devolve os vizinhos verdadeiros, ao custo de olhar cada vetor. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Busca por palavras** — Busca que só encontra textos que contêm as palavras da consulta. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Busca semântica** — Busca que ranqueia os textos pela proximidade de significado com a consulta, comparando embeddings. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Busca vetorial** — Etapa que converte a pergunta em embedding e devolve os vetores mais próximos dela num índice. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)

## C

- **Caso de teste** — Um teste isolado, com entradas definidas e critérios de sucesso. [golden-set](docs/04-evals/golden-set/README.md)
- **Cauda** — Conjunto de tokens individualmente improváveis que, somados, acabam pesando demais na distribuição. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Chunk** — Cada pedaço resultante da divisão de um texto, que vira o seu próprio vetor no índice. [chunking](docs/02-rag/chunking/README.md)
- **Chunking** — Processo de dividir um texto grande em segmentos menores antes de gerar os embeddings. [chunking](docs/02-rag/chunking/README.md)
- **Chunking de tamanho fixo** — Divisão do texto a cada N tokens, sem olhar o conteúdo. [chunking](docs/02-rag/chunking/README.md)
- **Chunking por estrutura** — Divisão do texto onde o próprio documento já divide (seções, parágrafos, títulos). [chunking](docs/02-rag/chunking/README.md)
- **Coleção** — Conjunto de pontos de um banco de vetores, dentro do qual a busca por similaridade acontece. [vector-database](docs/02-rag/vector-database/README.md)
- **Compactação** — Resumo automático das partes antigas de uma conversa para que ela continue além do limite da janela. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **Conjunto de teste** — Lista de entradas reais ou realistas, cada uma com a resposta certa marcada à mão, usada para medir se um prompt funciona. [prompting](docs/01-fundamentos/prompting/README.md)
- **Conjunto de treino** — Pares de entrada e saída correta usados para ajustar o modelo. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Context rot** — Perda de precisão e de lembrança do modelo à medida que o contexto cresce, mesmo antes de a janela encher. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **Corretor** — Lógica (código, modelo ou pessoa) que dá nota a algum aspecto do desempenho do sistema em um caso. [golden-set](docs/04-evals/golden-set/README.md)
- **Curva em U** — Padrão de desempenho em que o modelo aproveita melhor a informação do começo e do fim do contexto e pior a do meio. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)

## D

- **Decodificação restrita** — Geração em que, a cada passo, só tokens que mantêm a resposta dentro do schema podem ser sorteados (*constrained decoding*). [structured-output](docs/01-fundamentos/structured-output/README.md)
- **Dimensão** — Cada posição (cada número) de um vetor; o número de dimensões é o tamanho do vetor. [embeddings](docs/01-fundamentos/embeddings/README.md)

## E

- **Efeito colateral** — Mudança que uma tool provoca fora da conversa (abrir um chamado, enviar um e-mail), e que descartar a resposta do modelo não desfaz. [agentes](docs/03-agentes/agentes/README.md)
- **efSearch** — Parâmetro de consulta do HNSW que troca velocidade por recall: valores maiores deixam a busca mais lenta e mais próxima da exata. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Embedding** — Representação numérica de um texto, na prática um vetor produzido por um modelo, em que textos de significado parecido ficam próximos. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Encoding** — Nome de um par vocabulário + regras de tokenização, como `cl100k_base` ou `o200k_base`. [tokens](docs/01-fundamentos/tokens/README.md)
- **Enum** — Lista fechada de valores permitidos para um campo. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **Época** — Uma passada completa do treino por todos os exemplos do conjunto de treino. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Estado final** — O que de fato existe no ambiente ao fim da execução, como os chamados abertos, em oposição ao que o assistente escreveu. [golden-set](docs/04-evals/golden-set/README.md)
- **Eval** — Avaliação: dar uma entrada ao sistema e aplicar uma lógica de correção à saída para medir o sucesso. [golden-set](docs/04-evals/golden-set/README.md)
- **Expansão de chunks** — Pós-processamento que, para cada chunk encontrado, traz também os vizinhos dentro de uma janela. [chunking](docs/02-rag/chunking/README.md)

## F

- **Few-shot** — Uso do modelo com alguns exemplos da tarefa dentro do próprio prompt, sem alterar seus pesos. [prompting](docs/01-fundamentos/prompting/README.md)
- **Fine-tuning** — Continuar o treinamento de um modelo já pré-treinado com exemplos da sua tarefa, o que muda os pesos dele. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)

## G

- **Golden set** — Conjunto fixo de casos de teste, cada um com a entrada que o sistema deve tratar e o resultado esperado conferido por quem conhece o assunto, rodado antes e depois de cada mudança. [golden-set](docs/04-evals/golden-set/README.md)

## H

- **HNSW** — Índice aproximado em forma de grafo com várias camadas, em que a busca desce das ligações longas do topo para as curtas da base. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)

## I

- **Índice de payload** — Índice construído sobre um campo do payload usado em filtros, que acelera a filtragem. [vector-database](docs/02-rag/vector-database/README.md)
- **Índice de vetores** — Armazém dos vetores dos chunks, cada um guardado com um identificador que leva de volta ao texto. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)

## J

- **Janela de contexto** — Todo o texto que o modelo consegue consultar numa chamada, incluindo a resposta que ele gera, com tamanho máximo medido em tokens. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **JSON** — Formato de texto, muito usado para aplicações trocarem dados, com objetos de pares chave-valor, listas, textos, números e booleanos. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **JSON mode** — Modo mais antigo que garante apenas JSON válido, sem garantir que ele siga um schema. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **JSON Schema** — Padrão para descrever a estrutura de dados em JSON e validá-los. [structured-output](docs/01-fundamentos/structured-output/README.md)

## L

- **Laço do agente** — Ciclo em que o modelo produz uma saída, o código executa as tool calls pedidas e devolve os resultados, até o modelo responder sem pedir nenhuma tool. [agentes](docs/03-agentes/agentes/README.md)
- **Logits** — Pontuações brutas que o modelo calcula para cada token, antes de virarem probabilidades. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **LoRA** — Método de PEFT que congela os pesos do modelo e treina um par de matrizes pequenas por camada, cujo produto é somado aos pesos originais (*low-rank adaptation*). [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)

## M

- **max_tokens** — Parâmetro da API que define o teto de tokens da resposta. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **max_turns** — Limite de turnos do laço do agente; ao passar dele, o laço termina com um erro de limite em vez de uma resposta final. [agentes](docs/03-agentes/agentes/README.md)
- **Modelo base** — Modelo de linguagem já pré-treinado em muito texto, antes de ser especializado numa tarefa. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Modelo de embedding** — Rede neural treinada para transformar um texto em um vetor que preserva o significado como distância. [embeddings](docs/01-fundamentos/embeddings/README.md)

## N

- **Normalizar** — Dividir um vetor pelo seu comprimento para que ele passe a medir 1. [embeddings](docs/01-fundamentos/embeddings/README.md)

## P

- **Papel** — Frase do prompt que diz quem o modelo deve ser na tarefa, para orientar seu comportamento e tom. [prompting](docs/01-fundamentos/prompting/README.md)
- **Payload** — Carga de dados que acompanha o vetor de um ponto: os metadados do chunk, como plano, seção e texto. [vector-database](docs/02-rag/vector-database/README.md)
- **PEFT** — Família de técnicas de fine-tuning que treina só uma pequena parte de parâmetros, em vez do modelo todo (*parameter-efficient fine-tuning*). [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Pesos** — Números aprendidos (os parâmetros) que determinam o comportamento do modelo. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Ponto** — Registro de um banco de vetores, formado por um identificador, um vetor e, opcionalmente, um payload. [vector-database](docs/02-rag/vector-database/README.md)
- **Pós-filtragem** — Buscar os vizinhos mais próximos e só depois descartar os que não passam na condição, o que pode devolver menos de `k` resultados. [vector-database](docs/02-rag/vector-database/README.md)
- **Pré-filtragem** — Aplicar a condição sobre o payload antes da busca, de modo que a busca só considere os pontos que passam. [vector-database](docs/02-rag/vector-database/README.md)
- **Prefill** — Técnica de começar a resposta do modelo por você, dando um trecho inicial para ele continuar. [prompting](docs/01-fundamentos/prompting/README.md)
- **Prefixo de contexto** — Texto que identifica de onde o chunk vem (documento, seção), colocado na frente do chunk só no momento de gerar o embedding. [chunking](docs/02-rag/chunking/README.md)
- **Produto escalar** — Conta que multiplica dois vetores número a número e soma os resultados. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Prompt** — Texto entregue ao modelo para dizer o que fazer; funciona como a especificação da tarefa (instrução, contexto, exemplos e formato da resposta). [prompting](docs/01-fundamentos/prompting/README.md)
- **Prompt de sistema** — Instruções fixas da conversa (papel, regras, formato), enviadas separadas da mensagem do usuário. [prompting](docs/01-fundamentos/prompting/README.md)
- **Prompting** — Prática de escrever e ajustar o prompt até o modelo fazer a tarefa de forma confiável, sem retreinar o modelo. [prompting](docs/01-fundamentos/prompting/README.md)

## R

- **RAG** — *retrieval-augmented generation*: método que busca informação relevante numa base de conhecimento e a anexa ao prompt do usuário. [chunking](docs/02-rag/chunking/README.md)
- **Recall** — Fração dos vizinhos verdadeiros (os da busca exata) que a busca aproximada também devolveu. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Recusa** — Resposta em que o modelo se recusa a atender o pedido por motivo de segurança, e que pode não seguir o schema. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **Regressão** — Mudança que faz parar de funcionar algo que funcionava. [golden-set](docs/04-evals/golden-set/README.md)

## S

- **Schema** — Descrição formal da estrutura esperada de um dado: campos, tipos e valores permitidos. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **SDK** — Biblioteca que um fornecedor de modelos oferece para montar aplicações, no caso de agentes, com o laço, as tools e os limites já prontos. [agentes](docs/03-agentes/agentes/README.md)
- **SHA-256** — Impressão digital de um arquivo: uma sequência de 64 caracteres calculada a partir do conteúdo, que muda se qualquer caractere do arquivo mudar. [golden-set](docs/04-evals/golden-set/README.md)
- **Similaridade de cosseno** — Medida de proximidade entre dois vetores: o cosseno do ângulo entre eles, mais alto quanto mais apontam para a mesma direção. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Sobreposição** — Repetição, no início de um chunk, dos últimos tokens do chunk anterior, para que o que fica na fronteira apareça inteiro em algum deles. [chunking](docs/02-rag/chunking/README.md)
- **Softmax** — Função que converte os logits em probabilidades que somam 1. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Structured output** — Recurso de API que restringe a resposta do modelo a um schema, para que o resultado seja válido e analisável pelo código. [structured-output](docs/01-fundamentos/structured-output/README.md)

## T

- **Taxa de aprovação** — Fração dos casos do conjunto em que o corretor deu "passou". [golden-set](docs/04-evals/golden-set/README.md)
- **Temperatura** — Número que reformata as probabilidades antes do sorteio: valores baixos concentram a escolha nos tokens mais prováveis. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Token** — Pedaço de texto (palavra, subpalavra ou símbolo) que o modelo lê e gera, e que a API conta e cobra. [tokens](docs/01-fundamentos/tokens/README.md)
- **Tokenizador** — Programa que converte texto em uma lista de ids de tokens e converte de volta. [tokens](docs/01-fundamentos/tokens/README.md)
- **Tool** — Operação que o desenvolvedor define para o modelo, com nome, descrição e schema dos parâmetros. [tool-use](docs/03-agentes/tool-use/README.md)
- **Tool call** — Pedido que o modelo emite para usar uma tool, com o nome dela e os argumentos escolhidos. [tool-use](docs/03-agentes/tool-use/README.md)
- **Tool result** — Resposta que o código devolve ao modelo depois de executar a tool, incluindo mensagens de erro. [tool-use](docs/03-agentes/tool-use/README.md)
- **Tool use** — Contrato em que o modelo devolve o pedido estruturado de uma operação (nome da tool e argumentos), o código executa e o resultado volta à conversa; também chamado de function calling. [tool-use](docs/03-agentes/tool-use/README.md)
- **tool_choice** — Parâmetro da API que permite exigir que o modelo chame uma tool, em vez de deixar a escolha para ele; nem todo modelo aceita. [tool-use](docs/03-agentes/tool-use/README.md)
- **Top-p** — Limiar de probabilidade acumulada: só os tokens mais prováveis cuja soma alcança o limiar entram no sorteio. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Truncamento** — Corte do texto que passa do limite de entrada do modelo, que passa a considerar só o início. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Turno** — Uma passada completa pelo laço do agente: a saída do modelo e, se houver, a execução das tool calls que ela pediu. [agentes](docs/03-agentes/agentes/README.md)

## U

- **Upsert** — Operação que grava um ponto e, se já existir um com o mesmo id, o substitui. [vector-database](docs/02-rag/vector-database/README.md)

## V

- **Vetor** — Lista de números de ponto flutuante; no embedding, de tamanho fixo para cada modelo. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Vizinhos mais próximos** — Os vetores do índice que estão mais perto do vetor da pergunta; o número deles é o parâmetro `k`. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Vocabulário** — Tabela fixa de todos os tokens que um tokenizador conhece, cada um com seu id numérico. [tokens](docs/01-fundamentos/tokens/README.md)

## W

- **Workflow** — Sistema em que o modelo e as tools são orquestrados por caminhos de código definidos de antemão. [agentes](docs/03-agentes/agentes/README.md)

## Z

- **Zero-shot** — Uso do modelo só com uma instrução em linguagem natural, sem nenhum exemplo da tarefa. [prompting](docs/01-fundamentos/prompting/README.md)
