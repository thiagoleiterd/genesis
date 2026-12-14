# Glossário

> Arquivo gerado por `make build` a partir da seção Termos Novos de cada doc. Não edite à mão.


## A

- **Abstenção** — O modelo deixar de responder ou dizer que não sabe, em vez de arriscar um palpite. [alucinacao](docs/01-fundamentos/alucinacao/README.md)
- **Acurácia** — Fração de casos em que o juiz automático concorda com o rótulo humano de referência. [llm-as-judge](docs/04-evals/llm-as-judge/README.md)
- **Adaptador** — Arquivo com as matrizes pequenas aprendidas pelo LoRA, que só funciona junto com o modelo base em que foi treinado. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Agente** — Sistema em que o modelo dirige o próprio processo e o uso de tools, decidindo a cada passo o que fazer em seguida. [agentes](docs/03-agentes/agentes/README.md)
- **Ajuste fino supervisionado** — Fine-tuning feito com exemplos de respostas corretas para cada entrada (SFT, do inglês *supervised fine-tuning*). [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Alucinação** — Afirmação plausível, mas falsa, gerada por um modelo de linguagem, com a forma de uma resposta correta. [alucinacao](docs/01-fundamentos/alucinacao/README.md)
- **Ambiente isolado** — Runtime separado do host da aplicação onde comandos e código do agente rodam com limites. [sandbox-e-ambiente](docs/08-harness/sandbox-e-ambiente/README.md)
- **Amostragem** — Passo em que o modelo sorteia o próximo token de acordo com as probabilidades que calculou, em vez de pegar sempre o mais provável. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Ancoragem** — Basear a resposta em trechos do texto fornecido (*grounding*), de modo que cada afirmação possa ser conferida na fonte. [alucinacao](docs/01-fundamentos/alucinacao/README.md)
- **Aprendizado em contexto** — Capacidade do modelo de se adaptar a uma tarefa só com o que está no prompt (instruções e exemplos), sem atualizar seus pesos. [prompting](docs/01-fundamentos/prompting/README.md)
- **Argumentos** — Valores que o modelo escolhe para os parâmetros da tool numa tool call. [tool-use](docs/03-agentes/tool-use/README.md)
- **Attention budget** — “orçamento de atenção” limitado do modelo ao processar muitos tokens. [context-engineering](docs/05-custo-e-latencia/context-engineering/README.md)
- **Autorização no código** — Checagem determinística no host antes de executar uma tool, independente do pedido do modelo. [permissoes-de-tools](docs/06-seguranca/permissoes-de-tools/README.md)

## B

- **Backlog** — Mensagens aguardando processamento; cresce quando consumo < produção. [filas-e-picos](docs/07-producao/filas-e-picos/README.md)
- **Banco de vetores** — Sistema que guarda vetores junto de metadados, grava de forma durável e responde a buscas por similaridade combináveis com condições sobre os metadados. [vector-database](docs/02-rag/vector-database/README.md)
- **Barreira de privilégio** — Camada no código que valida e limita quais tools podem executar, independentemente do pedido do modelo. [prompt-injection](docs/06-seguranca/prompt-injection/README.md)
- **Baseline** — Taxa ou score de referência (por exemplo a versão em produção) contra a qual o PR é comparado. [evals-no-ci](docs/04-evals/evals-no-ci/README.md)
- **Batch** — Envio de múltiplas requisições de modelo para processamento assíncrono com preço e throughput diferenciados. [batch](docs/05-custo-e-latencia/batch/README.md)
- **Bi-encoder** — Modelo que codifica a pergunta e cada documento separadamente, como o modelo de embedding da busca vetorial. [reranking](docs/02-rag/reranking/README.md)
- **BM25** — *Best Matching 25*: função de ranking que dá a cada chunk uma nota pelas palavras da pergunta que ele contém, somando um peso por palavra. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **BPE** — *byte pair encoding*: algoritmo que monta o vocabulário juntando os pares de símbolos mais frequentes do texto de treino. [tokens](docs/01-fundamentos/tokens/README.md)
- **Busca aproximada** — Busca (ANN, *approximate nearest neighbors*) que não olha todos os vetores e por isso pode deixar de devolver algum dos vizinhos verdadeiros. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Busca exata** — Busca que compara a pergunta com todos os vetores do índice e sempre devolve os vizinhos verdadeiros, ao custo de olhar cada vetor. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Busca híbrida** — Técnica que roda mais de um método de busca (em geral a lexical, por palavras, e a vetorial) e junta os resultados numa só lista ordenada. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Busca por palavras** — Busca que só encontra textos que contêm as palavras da consulta. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Busca semântica** — Busca que ranqueia os textos pela proximidade de significado com a consulta, comparando embeddings. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Busca vetorial** — Etapa que converte a pergunta em embedding e devolve os vetores mais próximos dela num índice. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)

## C

- **cache_control** — Campo da API que marca blocos ou ativa cache automático para definir o que entra no prefixo cacheável. [prompt-caching](docs/05-custo-e-latencia/prompt-caching/README.md)
- **Calibração** — Ajustar prompt, rubrica ou modelo do juiz até a concordância com humanos ficar aceitável no conjunto rotulado; no diagrama, “calibrar concordância”. [llm-as-judge](docs/04-evals/llm-as-judge/README.md)
- **Candidatos** — Os resultados preliminares de uma busca (por exemplo, os N vizinhos mais próximos), que o reranker reordena. [reranking](docs/02-rag/reranking/README.md)
- **Caso de teste** — Um teste isolado, com entradas definidas e critérios de sucesso. [golden-set](docs/04-evals/golden-set/README.md)
- **Cauda** — Conjunto de tokens individualmente improváveis que, somados, acabam pesando demais na distribuição. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Checagem determinística** — Validação por regras fixas (schema, lint, allowlist) em vez de inferência do LLM. [verificacao-e-hooks](docs/08-harness/verificacao-e-hooks/README.md)
- **Checkpoint** — Ponto em que o fluxo salva estado e pausa até entrada externa. [human-in-the-loop](docs/03-agentes/human-in-the-loop/README.md)
- **Chunk** — Cada pedaço resultante da divisão de um texto, que vira o seu próprio vetor no índice. [chunking](docs/02-rag/chunking/README.md)
- **Chunking** — Processo de dividir um texto grande em segmentos menores antes de gerar os embeddings. [chunking](docs/02-rag/chunking/README.md)
- **Chunking de tamanho fixo** — Divisão do texto a cada N tokens, sem olhar o conteúdo. [chunking](docs/02-rag/chunking/README.md)
- **Chunking por estrutura** — Divisão do texto onde o próprio documento já divide (seções, parágrafos, títulos). [chunking](docs/02-rag/chunking/README.md)
- **Citação** — Ligação entre uma afirmação da resposta e o trecho da fonte que a sustenta, formada por um ponteiro e, em geral, pelo trecho citado. [citacoes](docs/02-rag/citacoes/README.md)
- **Citação nativa** — Recurso da API de um fornecedor que devolve as citações em campos próprios, com ponteiros e trechos já estruturados; o formato depende do fornecedor. [citacoes](docs/02-rag/citacoes/README.md)
- **Citação por prompt** — Jeito de obter citações em que o prompt pede ao modelo marcadores e trechos no texto da resposta, que o código da aplicação lê e confere. [citacoes](docs/02-rag/citacoes/README.md)
- **Classifier** — Avaliador que atribui rótulos discretos para agrupar resultados (termo Braintrust). [rubricas](docs/04-evals/rubricas/README.md)
- **Cliente MCP** — Componente dentro do host que fala o protocolo com um servidor MCP. [mcp](docs/03-agentes/mcp/README.md)
- **Cohen κ** — Estatística de concordância entre dois juízes categóricos que desconta acordo por acaso. [llm-as-judge](docs/04-evals/llm-as-judge/README.md)
- **Coleção** — Conjunto de pontos de um banco de vetores, dentro do qual a busca por similaridade acontece. [vector-database](docs/02-rag/vector-database/README.md)
- **Combinação linear** — Fusão que soma as notas normalizadas dos métodos, cada uma multiplicada por um peso. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Compactação** — Resumo automático das partes antigas de uma conversa para que ela continue além do limite da janela. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **Conjunto de teste** — Lista de entradas reais ou realistas, cada uma com a resposta certa marcada à mão, usada para medir se um prompt funciona. [prompting](docs/01-fundamentos/prompting/README.md)
- **Conjunto de treino** — Pares de entrada e saída correta usados para ajustar o modelo. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Conteúdo não confiável** — Texto cuja origem o aplicativo não controla e que não deve ser tratado como instrução de sistema. [prompt-injection](docs/06-seguranca/prompt-injection/README.md)
- **Context engineering** — Curadoria iterativa dos tokens enviados ao modelo a cada turno. [context-engineering](docs/05-custo-e-latencia/context-engineering/README.md)
- **Context Precision** — Métrica Ragas que penaliza chunks relevantes ranqueados abaixo dos irrelevantes. [metricas-de-retrieval](docs/04-evals/metricas-de-retrieval/README.md)
- **Context rot** — Perda de precisão e de lembrança do modelo à medida que o contexto cresce, mesmo antes de a janela encher. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **Contexto por agente** — Fatia de janela de contexto entregue a cada worker, em vez de um histórico monolítico. [multi-agente](docs/03-agentes/multi-agente/README.md)
- **Corretor** — Lógica (código, modelo ou pessoa) que dá nota a algum aspecto do desempenho do sistema em um caso. [golden-set](docs/04-evals/golden-set/README.md)
- **Critério binário** — Regra avaliada como passou ou falhou, sem escala subjetiva intermediária. [rubricas](docs/04-evals/rubricas/README.md)
- **Cross-encoder** — Modelo que processa a pergunta e o documento juntos, como um par, e devolve uma única nota de relevância. [reranking](docs/02-rag/reranking/README.md)
- **Curva em U** — Padrão de desempenho em que o modelo aproveita melhor a informação do começo e do fim do contexto e pior a do meio. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)

## D

- **Dead letter queue** — Destino para mensagens que falharam após retries. [filas-e-picos](docs/07-producao/filas-e-picos/README.md)
- **Decodificação restrita** — Geração em que, a cada passo, só tokens que mantêm a resposta dentro do schema podem ser sorteados (*constrained decoding*). [structured-output](docs/01-fundamentos/structured-output/README.md)
- **Delta de texto** — Fragmento parcial de texto (ou de outro campo) enviado num evento de stream, para ser concatenado no cliente. [streaming](docs/05-custo-e-latencia/streaming/README.md)
- **Detector** — Componente que localiza entidades sensíveis em texto ou imagem antes do processamento. [pii](docs/06-seguranca/pii/README.md)
- **Dimensão** — Cada posição (cada número) de um vetor; o número de dimensões é o tamanho do vetor. [embeddings](docs/01-fundamentos/embeddings/README.md)

## E

- **Efeito colateral** — Mudança que uma tool provoca fora da conversa (abrir um chamado, enviar um e-mail), e que descartar a resposta do modelo não desfaz. [agentes](docs/03-agentes/agentes/README.md)
- **Effort** — Parâmetro (em modelos compatíveis da Anthropic) que reduz ou aumenta esforço de raciocínio, afetando latência e custo no mesmo modelo. [escolha-de-modelo](docs/05-custo-e-latencia/escolha-de-modelo/README.md)
- **efSearch** — Parâmetro de consulta do HNSW que troca velocidade por recall: valores maiores deixam a busca mais lenta e mais próxima da exata. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Embedding** — Representação numérica de um texto, na prática um vetor produzido por um modelo, em que textos de significado parecido ficam próximos. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Embedding multimodal** — Embedding que um mesmo modelo, ou par de modelos treinados juntos, calcula para texto e para imagem, de modo que os vetores sejam comparáveis. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Encoding** — Nome de um par vocabulário + regras de tokenização, como `cl100k_base` ou `o200k_base`. [tokens](docs/01-fundamentos/tokens/README.md)
- **Enum** — Lista fechada de valores permitidos para um campo. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **Época** — Uma passada completa do treino por todos os exemplos do conjunto de treino. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Escolha de modelo** — Decisão de qual modelo (ou combinação) usar em cada etapa, equilibrando capacidade, velocidade e custo com evals no seu dado. [escolha-de-modelo](docs/05-custo-e-latencia/escolha-de-modelo/README.md)
- **Escopos OAuth** — Strings que definem quais operações um access token pode realizar em um recurso protegido. [permissoes-de-tools](docs/06-seguranca/permissoes-de-tools/README.md)
- **Espaço compartilhado** — Espaço vetorial em que textos e imagens de mesmo assunto ficam próximos, de modo que uma pergunta em texto pode buscar imagens. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Estado final** — O que de fato existe no ambiente ao fim da execução, como os chamados abertos, em oposição ao que o assistente escreveu. [golden-set](docs/04-evals/golden-set/README.md)
- **Estado fora do modelo** — Histórico, fatos e marcadores guardados em store do host, não nos pesos do LLM. [memoria-e-estado](docs/08-harness/memoria-e-estado/README.md)
- **Eval** — Avaliação: dar uma entrada ao sistema e aplicar uma lógica de correção à saída para medir o sucesso. [golden-set](docs/04-evals/golden-set/README.md)
- **Evals no CI** — Execução automatizada do golden set e corretores no pipeline de integração contínua, usualmente em pull requests. [evals-no-ci](docs/04-evals/evals-no-ci/README.md)
- **Evidência no prompt** — Neste doc, a condição de o texto que vai ao modelo conter o fato de que a resposta precisa, além de o item certo ter sido achado. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Expansão de chunks** — Pós-processamento que, para cada chunk encontrado, traz também os vizinhos dentro de uma janela. [chunking](docs/02-rag/chunking/README.md)
- **Exponential backoff** — Espera que dobra a cada falha até um teto máximo. [retries-e-fallbacks](docs/07-producao/retries-e-fallbacks/README.md)

## F

- **Fallback** — Caminho alternativo (modelo, região ou provedor) quando o primário falha após a política de retries. [retries-e-fallbacks](docs/07-producao/retries-e-fallbacks/README.md)
- **Few-shot** — Uso do modelo com alguns exemplos da tarefa dentro do próprio prompt, sem alterar seus pesos. [prompting](docs/01-fundamentos/prompting/README.md)
- **Fila de mensagens** — Buffer assíncrono entre produtor e consumidor de tarefas. [filas-e-picos](docs/07-producao/filas-e-picos/README.md)
- **Filtro de paths** — Configuração do CI que limita em quais arquivos alterados o job de eval dispara. [evals-no-ci](docs/04-evals/evals-no-ci/README.md)
- **Fine-tuning** — Continuar o treinamento de um modelo já pré-treinado com exemplos da sua tarefa, o que muda os pesos dele. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Frequência do termo** — *term frequency* (tf): número de vezes que a palavra aparece no chunk. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Fusão** — Passo que combina os rankings de métodos diferentes num único ranking. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)

## G

- **Gate** — Regra que falha o pipeline quando a métrica fica abaixo do limite acordado. [evals-no-ci](docs/04-evals/evals-no-ci/README.md)
- **gen_ai.operation.name** — Atributo OpenTelemetry que identifica o tipo de operação (`chat`, `retrieval`, etc.) para agregação e alertas. [observabilidade](docs/07-producao/observabilidade/README.md)
- **Golden set** — Conjunto fixo de casos de teste, cada um com a entrada que o sistema deve tratar e o resultado esperado conferido por quem conhece o assunto, rodado antes e depois de cada mudança. [golden-set](docs/04-evals/golden-set/README.md)
- **Granularidade da citação** — Tamanho da menor unidade que pode ser citada (a frase, o chunk, o bloco), definido pela divisão do documento. [citacoes](docs/02-rag/citacoes/README.md)
- **Guardrails** — Controles programáveis em pontos fixos do fluxo (entrada, saída, tools) que aplicam políticas de segurança e formato. [guardrails](docs/06-seguranca/guardrails/README.md)

## H

- **Handshake** — Fase inicial em que cliente e servidor concordam versão e capacidades antes das chamadas operacionais (no legado, `initialize` + `notifications/initialized`). [mcp](docs/03-agentes/mcp/README.md)
- **Harness** — Runtime ao redor do modelo que monta contexto, executa o laço agente–tools–ambiente e aplica limites e políticas. [anatomia-do-harness](docs/08-harness/anatomia-do-harness/README.md)
- **HNSW** — Índice aproximado em forma de grafo com várias camadas, em que a busca desce das ligações longas do topo para as curtas da base. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Hooks** — Pontos no harness onde código do host intercepta ou altera tool calls (e outros eventos) antes ou depois da execução. [anatomia-do-harness](docs/08-harness/anatomia-do-harness/README.md)
- **Host** — Aplicação de IA (IDE, agente, chat) que inicia a conexão MCP e orquestra o modelo. [mcp](docs/03-agentes/mcp/README.md)
- **Human-in-the-loop** — Padrão que exige decisão humana antes de continuar ações sensíveis. [human-in-the-loop](docs/03-agentes/human-in-the-loop/README.md)

## I

- **IDF** — *inverse document frequency*: peso de uma palavra que cresce quando ela ocorre em poucos chunks da base. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Índice de payload** — Índice construído sobre um campo do payload usado em filtros, que acelera a filtragem. [vector-database](docs/02-rag/vector-database/README.md)
- **Índice de vetores** — Armazém dos vetores dos chunks, cada um guardado com um identificador que leva de volta ao texto. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Injeção direta** — Ataque em que o próprio texto do usuário no chat tenta sobrepor o prompt do sistema. [prompt-injection](docs/06-seguranca/prompt-injection/README.md)
- **Injeção indireta** — Ataque em que instruções vêm de fontes externas (página, arquivo, e-mail, tool result) lidas pelo modelo. [prompt-injection](docs/06-seguranca/prompt-injection/README.md)
- **inputSchema** — Schema JSON dos parâmetros de uma tool MCP, mapeado pelo host para o formato de tool calling do modelo. [mcp](docs/03-agentes/mcp/README.md)
- **Instruções** — Texto persistente no contexto do agente (sistema, `AGENTS.md` ou regras) que define papel e limites em todo turno. [instrucoes-e-skills](docs/08-harness/instrucoes-e-skills/README.md)
- **Interação tardia** — Comparação em que cada vetor da pergunta procura o vetor mais parecido da página e as notas somam, em vez de comparar um único vetor por página. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **ITPM** — Limite de tokens de entrada por minuto na API Anthropic. [rate-limits](docs/07-producao/rate-limits/README.md)

## J

- **Janela de contexto** — Todo o texto que o modelo consegue consultar numa chamada, incluindo a resposta que ele gera, com tamanho máximo medido em tokens. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **Janela de fusão** — Quantidade de resultados que entram na fusão (no script deste doc, aplicada a cada lista). [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Jitter** — Aleatoriedade somada ao backoff para evitar que muitos clientes retentem no mesmo instante. [retries-e-fallbacks](docs/07-producao/retries-e-fallbacks/README.md)
- **JSON** — Formato de texto, muito usado para aplicações trocarem dados, com objetos de pares chave-valor, listas, textos, números e booleanos. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **JSON mode** — Modo mais antigo que garante apenas JSON válido, sem garantir que ele siga um schema. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **JSON Schema** — Padrão para descrever a estrutura de dados em JSON e validá-los. [structured-output](docs/01-fundamentos/structured-output/README.md)

## K

- **KV store** — Armazenamento chave-valor no host onde o harness grava e lê memória de curto prazo. [memoria-e-estado](docs/08-harness/memoria-e-estado/README.md)

## L

- **Laço do agente** — Ciclo em que o modelo produz uma saída, o código executa as tool calls pedidas e devolve os resultados, até o modelo responder sem pedir nenhuma tool. [agentes](docs/03-agentes/agentes/README.md)
- **Laço embutido** — Implementação do laço do agente dentro de um SDK ou framework, em oposição a um laço escrito à mão na aplicação. [anatomia-do-harness](docs/08-harness/anatomia-do-harness/README.md)
- **Legenda de figura** — Descrição em linguagem natural de uma figura, escrita por uma pessoa ou por um modelo, que permite indexá-la como texto. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **LLM-as-judge** — Corretor que usa um modelo de linguagem para julgar respostas contra critérios definidos, em vez de comparar só strings ou estados. [llm-as-judge](docs/04-evals/llm-as-judge/README.md)
- **Log de eventos** — Registro ordenado do que cada passo fez, base para replay e auditoria. [workflows](docs/03-agentes/workflows/README.md)
- **Logits** — Pontuações brutas que o modelo calcula para cada token, antes de virarem probabilidades. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **LoRA** — Método de PEFT que congela os pesos do modelo e treina um par de matrizes pequenas por camada, cujo produto é somado aos pesos originais (*low-rank adaptation*). [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)

## M

- **Mascaramento** — Substituição ou ofuscação de valores sensíveis por tokens seguros no fluxo. [pii](docs/06-seguranca/pii/README.md)
- **max_tokens** — Parâmetro da API que define o teto de tokens da resposta. [janela-de-contexto](docs/01-fundamentos/janela-de-contexto/README.md)
- **max_turns** — Limite de turnos do laço do agente; ao passar dele, o laço termina com um erro de limite em vez de uma resposta final. [agentes](docs/03-agentes/agentes/README.md)
- **MCP** — Protocolo aberto (JSON-RPC) para hosts de IA consumirem tools, resources e prompts de servidores externos padronizados. [mcp](docs/03-agentes/mcp/README.md)
- **Memória e estado** — Dados que o harness persiste fora do modelo para continuidade entre turnos ou sessões. [memoria-e-estado](docs/08-harness/memoria-e-estado/README.md)
- **Métricas de retrieval** — Medidas offline que comparam resultados ranqueados da busca com relevância rotulada por consulta. [metricas-de-retrieval](docs/04-evals/metricas-de-retrieval/README.md)
- **Modalidade** — Tipo de dado em que uma informação está: texto, imagem, áudio ou vídeo. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Modelo base** — Modelo de linguagem já pré-treinado em muito texto, antes de ser especializado numa tarefa. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Modelo de embedding** — Rede neural treinada para transformar um texto em um vetor que preserva o significado como distância. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Modelo de visão e linguagem** — Modelo (VLM) que recebe imagem e texto e escreve texto; usado para gerar legendas e para responder perguntas sobre imagens. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Montagem do contexto** — Etapa em que o host junta instruções de sistema, definições de tools e histórico antes de cada inferência. [anatomia-do-harness](docs/08-harness/anatomia-do-harness/README.md)
- **MRR** — Média, sobre várias consultas, do inverso da posição do primeiro resultado relevante. [metricas-de-retrieval](docs/04-evals/metricas-de-retrieval/README.md)
- **Multi-agente** — Arquitetura com vários papéis ou laços cooperando numa tarefa. [multi-agente](docs/03-agentes/multi-agente/README.md)

## N

- **NLI** — *natural language inference*: tarefa de decidir se um texto (a premissa) implica outro (a hipótese); usada para conferir se uma citação sustenta uma afirmação. [citacoes](docs/02-rag/citacoes/README.md)
- **Normalização min-max** — Escalar as notas de uma lista para a faixa de 0 a 1, subtraindo o menor valor e dividindo pela diferença entre o maior e o menor. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Normalização por tamanho** — Desconto que o BM25 dá à nota de chunks mais longos que a média. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Normalizar** — Dividir um vetor pelo seu comprimento para que ele passe a medir 1. [embeddings](docs/01-fundamentos/embeddings/README.md)

## O

- **Observabilidade** — Prática de instrumentar fluxos com LLM para ver etapas, latência e tokens e isolar falhas além da resposta final. [observabilidade](docs/07-producao/observabilidade/README.md)
- **OCR** — *Optical character recognition*: programa que lê as letras de uma imagem e devolve o texto. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Offline** — Avaliação feita antes do deploy, sem tráfego de usuário real. [metricas-de-retrieval](docs/04-evals/metricas-de-retrieval/README.md)
- **Orquestrador-workers** — Padrão em que um orquestrador delega dinamicamente a workers e sintetiza resultados. [multi-agente](docs/03-agentes/multi-agente/README.md)

## P

- **Papel** — Frase do prompt que diz quem o modelo deve ser na tarefa, para orientar seu comportamento e tom. [prompting](docs/01-fundamentos/prompting/README.md)
- **Parâmetro b** — Controla a normalização por tamanho, de 0 (desligada) a 1 (completa). [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Parâmetro k1** — Controla a rapidez com que a nota de uma palavra satura com a frequência do termo. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Payload** — Carga de dados que acompanha o vetor de um ponto: os metadados do chunk, como plano, seção e texto. [vector-database](docs/02-rag/vector-database/README.md)
- **PEFT** — Família de técnicas de fine-tuning que treina só uma pequena parte de parâmetros, em vez do modelo todo (*parameter-efficient fine-tuning*). [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **Permissões de tools** — Disciplina de vincular cada tool a escopos OAuth e bloquear execução quando o token do usuário não autoriza. [permissoes-de-tools](docs/06-seguranca/permissoes-de-tools/README.md)
- **Pesos** — Números aprendidos (os parâmetros) que determinam o comportamento do modelo. [fine-tuning](docs/01-fundamentos/fine-tuning/README.md)
- **PII** — Informação que identifica ou permite identificar uma pessoa natural viva. [pii](docs/06-seguranca/pii/README.md)
- **Política do sandbox** — Regras (allowlist, quotas, rede) aplicadas antes de executar uma tool. [sandbox-e-ambiente](docs/08-harness/sandbox-e-ambiente/README.md)
- **Polling** — Consultas repetidas ao status do lote até a conclusão do processamento. [batch](docs/05-custo-e-latencia/batch/README.md)
- **Ponteiro** — Parte da citação que diz onde está a fonte: o id de um chunk, uma posição em caracteres, uma página ou um bloco. [citacoes](docs/02-rag/citacoes/README.md)
- **Ponto** — Registro de um banco de vetores, formado por um identificador, um vetor e, opcionalmente, um payload. [vector-database](docs/02-rag/vector-database/README.md)
- **Pontuação de relevância** — Nota que o reranker dá a um par pergunta e documento; vale para ordenar candidatos de uma mesma pergunta. [reranking](docs/02-rag/reranking/README.md)
- **Pós-filtragem** — Buscar os vizinhos mais próximos e só depois descartar os que não passam na condição, o que pode devolver menos de `k` resultados. [vector-database](docs/02-rag/vector-database/README.md)
- **Pré-filtragem** — Aplicar a condição sobre o payload antes da busca, de modo que a busca só considere os pontos que passam. [vector-database](docs/02-rag/vector-database/README.md)
- **Precisão de citação** — Fração das citações que não são irrelevantes para a afirmação a que estão ligadas (em outra formulação, as que a sustentam). [citacoes](docs/02-rag/citacoes/README.md)
- **Precision@k** — Entre os k primeiros resultados devolvidos, quantos são relevantes. [metricas-de-retrieval](docs/04-evals/metricas-de-retrieval/README.md)
- **Prefill** — Técnica de começar a resposta do modelo por você, dando um trecho inicial para ele continuar. [prompting](docs/01-fundamentos/prompting/README.md)
- **Prefixo de contexto** — Texto que identifica de onde o chunk vem (documento, seção), colocado na frente do chunk só no momento de gerar o embedding. [chunking](docs/02-rag/chunking/README.md)
- **Produto escalar** — Conta que multiplica dois vetores número a número e soma os resultados. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Prompt** — Texto entregue ao modelo para dizer o que fazer; funciona como a especificação da tarefa (instrução, contexto, exemplos e formato da resposta). [prompting](docs/01-fundamentos/prompting/README.md)
- **Prompt caching** — Reutilização de prefixos de prompt processados, cobrados com tarifas de escrita/leitura de cache. [prompt-caching](docs/05-custo-e-latencia/prompt-caching/README.md)
- **Prompt de sistema** — Instruções fixas da conversa (papel, regras, formato), enviadas separadas da mensagem do usuário. [prompting](docs/01-fundamentos/prompting/README.md)
- **Prompt injection** — Vulnerabilidade em que instruções maliciosas misturadas a entradas ou dados externos alteram o comportamento do modelo na aplicação. [prompt-injection](docs/06-seguranca/prompt-injection/README.md)
- **Prompt sanitizado** — Mensagem enviada ao modelo depois de remover ou redigir PII. [pii](docs/06-seguranca/pii/README.md)
- **Prompting** — Prática de escrever e ajustar o prompt até o modelo fazer a tarefa de forma confiável, sem retreinar o modelo. [prompting](docs/01-fundamentos/prompting/README.md)

## R

- **RAG** — *retrieval-augmented generation*: método que busca informação relevante numa base de conhecimento e a anexa ao prompt do usuário. [chunking](docs/02-rag/chunking/README.md)
- **RAG multimodal** — RAG cuja base de conhecimento inclui informação em outras modalidades além do texto (figuras, áudio, vídeo) e cuja busca precisa encontrá-la. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Rail de validação de entrada** — Checagem aplicada à mensagem do usuário ou contexto recuperado antes de chamar o modelo. [guardrails](docs/06-seguranca/guardrails/README.md)
- **Rail de validação de saída** — Checagem aplicada ao texto ou estrutura gerada pelo modelo antes de exibir ou encaminhar a sistemas. [guardrails](docs/06-seguranca/guardrails/README.md)
- **Rate limit** — Teto de uso (requisições ou tokens) num período, aplicado por provedor ou aplicação. [rate-limits](docs/07-producao/rate-limits/README.md)
- **Recall** — Fração dos vizinhos verdadeiros (os da busca exata) que a busca aproximada também devolveu. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Recall de citação** — Fração das afirmações da resposta que são inteiramente sustentadas pelos trechos que elas citam. [citacoes](docs/02-rag/citacoes/README.md)
- **Recall@k** — Entre todos os relevantes da consulta, quantos aparecem nos k primeiros. [metricas-de-retrieval](docs/04-evals/metricas-de-retrieval/README.md)
- **Recusa** — Resposta em que o modelo se recusa a atender o pedido por motivo de segurança, e que pode não seguir o schema. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **Regressão** — Mudança que faz parar de funcionar algo que funcionava. [golden-set](docs/04-evals/golden-set/README.md)
- **Reranker** — Componente que recebe a pergunta e uma lista de documentos e devolve uma pontuação de relevância para cada um. [reranking](docs/02-rag/reranking/README.md)
- **Reranking** — Etapa que reordena os candidatos de uma busca pontuando cada um com a pergunta e o chunk lidos juntos, para que só os melhores sigam para o prompt. [reranking](docs/02-rag/reranking/README.md)
- **Resumo de histórico** — Substituição ou síntese de mensagens antigas para caber na janela de contexto. [memoria-e-estado](docs/08-harness/memoria-e-estado/README.md)
- **Retry** — Nova tentativa automática de um passo após falha, sem reiniciar o fluxo inteiro. [workflows](docs/03-agentes/workflows/README.md)
- **Retry-After** — Cabeçalho HTTP que indica quantos segundos esperar antes de nova tentativa. [rate-limits](docs/07-producao/rate-limits/README.md)
- **Roteagem por etapa** — Atribuir modelos diferentes a etapas distintas do mesmo fluxo, conforme a dificuldade medida em evals. [escolha-de-modelo](docs/05-custo-e-latencia/escolha-de-modelo/README.md)
- **Roteamento** — Padrão que classifica a entrada e encaminha para subprocessos especializados. [workflows](docs/03-agentes/workflows/README.md)
- **RPM** — Limite de requisições por minuto na API Anthropic. [rate-limits](docs/07-producao/rate-limits/README.md)
- **RRF** — *Reciprocal Rank Fusion*: fusão que soma 1 / (k + posição) de cada chunk em cada ranking e ignora as notas. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Rubrica** — Lista de critérios de aprovação, preferencialmente binários e observáveis, usada por humanos e por juiz automatizado. [rubricas](docs/04-evals/rubricas/README.md)
- **Run** — Na LangSmith, uma unidade de trabalho (modelo, tool, retrieval) associada a um trace por trace id. [observabilidade](docs/07-producao/observabilidade/README.md)
- **Runtime gerenciado** — Pacote de laço, tools, limites, sessões e tracing oferecido por um SDK em vez de implementação manual sobre a API do modelo. [anatomia-do-harness](docs/08-harness/anatomia-do-harness/README.md)

## S

- **Sandbox e ambiente** — Camada do harness que executa tools com isolamento de processo, rede e disco. [sandbox-e-ambiente](docs/08-harness/sandbox-e-ambiente/README.md)
- **Saturação** — Comportamento em que a contribuição de uma palavra para a nota tem um teto, por mais vezes que ela se repita. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Schema** — Descrição formal da estrutura esperada de um dado: campos, tipos e valores permitidos. [structured-output](docs/01-fundamentos/structured-output/README.md)
- **Scorer** — Avaliador que produz nota numérica a partir de critérios (termo Braintrust). [rubricas](docs/04-evals/rubricas/README.md)
- **SDK** — Biblioteca que um fornecedor de modelos oferece para montar aplicações, no caso de agentes, com o laço, as tools e os limites já prontos. [agentes](docs/03-agentes/agentes/README.md)
- **Seletor por posição** — Ponteiro que guarda o início e o fim do trecho em caracteres, e por isso aponta para o lugar errado quando o texto muda. [citacoes](docs/02-rag/citacoes/README.md)
- **Seletor por trecho** — Ponteiro que copia o trecho e guarda um pedaço do texto antes e depois dele, e por isso continua achando o trecho quando o texto ao redor muda. [citacoes](docs/02-rag/citacoes/README.md)
- **Servidor MCP** — Processo ou serviço que expõe capabilities (tools, resources, prompts) pelo protocolo. [mcp](docs/03-agentes/mcp/README.md)
- **SHA-256** — Impressão digital de um arquivo: uma sequência de 64 caracteres calculada a partir do conteúdo, que muda se qualquer caractere do arquivo mudar. [golden-set](docs/04-evals/golden-set/README.md)
- **Similaridade de cosseno** — Medida de proximidade entre dois vetores: o cosseno do ângulo entre eles, mais alto quanto mais apontam para a mesma direção. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Skills** — Procedimentos empacotados (por exemplo `SKILL.md`) carregados sob demanda quando relevantes ou invocados pelo nome. [instrucoes-e-skills](docs/08-harness/instrucoes-e-skills/README.md)
- **Sobreposição** — Repetição, no início de um chunk, dos últimos tokens do chunk anterior, para que o que fica na fronteira apareça inteiro em algum deles. [chunking](docs/02-rag/chunking/README.md)
- **Softmax** — Função que converte os logits em probabilidades que somam 1. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Span** — Registro de uma etapa dentro do trace, com duração, atributos e tokens quando aplicável; equivale conceitualmente a uma run na LangSmith. [observabilidade](docs/07-producao/observabilidade/README.md)
- **SSE** — *server-sent events*: conexão HTTP em que o servidor empurra eventos ao cliente em sequência. [streaming](docs/05-custo-e-latencia/streaming/README.md)
- **Step-up de escopo** — Fluxo que pede permissões adicionais quando a operação exige escopos ausentes no token atual. [permissoes-de-tools](docs/06-seguranca/permissoes-de-tools/README.md)
- **Stopwords** — Palavras muito comuns da língua ("o", "de", "que") que se descartam antes da busca por palavras porque não distinguem um chunk de outro. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Streaming** — Entrega incremental da resposta do modelo, em eventos, em vez de um único JSON no fim. [streaming](docs/05-custo-e-latencia/streaming/README.md)
- **Structured output** — Recurso de API que restringe a resposta do modelo a um schema, para que o resultado seja válido e analisável pelo código. [structured-output](docs/01-fundamentos/structured-output/README.md)

## T

- **Taxa de aprovação** — Fração dos casos do conjunto em que o corretor deu "passou". [golden-set](docs/04-evals/golden-set/README.md)
- **Temperatura** — Número que reformata as probabilidades antes do sorteio: valores baixos concentram a escolha nos tokens mais prováveis. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **TF-IDF** — Medida de quão importante uma palavra é para um documento numa coleção, da qual o BM25 é um refinamento. [busca-hibrida-bm25](docs/02-rag/busca-hibrida-bm25/README.md)
- **Token** — Pedaço de texto (palavra, subpalavra ou símbolo) que o modelo lê e gera, e que a API conta e cobra. [tokens](docs/01-fundamentos/tokens/README.md)
- **Token bucket** — Algoritmo em que créditos de capacidade se reabastecem continuamente até um máximo (não confundir com tokens de LLM). [rate-limits](docs/07-producao/rate-limits/README.md)
- **Token OAuth** — Credencial delegada obtida após consentimento do usuário, com tempo de vida e escopos limitados. [permissoes-de-tools](docs/06-seguranca/permissoes-de-tools/README.md)
- **Token visual** — Unidade em que a API do fornecedor do exemplo conta uma imagem: cada bloco de 28 × 28 pixels vale um, e o custo da imagem é o número de blocos. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Tokenizador** — Programa que converte texto em uma lista de ids de tokens e converte de volta. [tokens](docs/01-fundamentos/tokens/README.md)
- **Tool** — Operação que o desenvolvedor define para o modelo, com nome, descrição e schema dos parâmetros. [tool-use](docs/03-agentes/tool-use/README.md)
- **Tool call** — Pedido que o modelo emite para usar uma tool, com o nome dela e os argumentos escolhidos. [tool-use](docs/03-agentes/tool-use/README.md)
- **Tool result** — Resposta que o código devolve ao modelo depois de executar a tool, incluindo mensagens de erro. [tool-use](docs/03-agentes/tool-use/README.md)
- **Tool use** — Contrato em que o modelo devolve o pedido estruturado de uma operação (nome da tool e argumentos), o código executa e o resultado volta à conversa; também chamado de function calling. [tool-use](docs/03-agentes/tool-use/README.md)
- **tool_choice** — Parâmetro da API que permite exigir que o modelo chame uma tool, em vez de deixar a escolha para ele; nem todo modelo aceita. [tool-use](docs/03-agentes/tool-use/README.md)
- **Top-p** — Limiar de probabilidade acumulada: só os tokens mais prováveis cuja soma alcança o limiar entram no sorteio. [temperatura-e-top-p](docs/01-fundamentos/temperatura-e-top-p/README.md)
- **Trace** — Coleção hierárquica de spans que descreve uma operação de ponta a ponta (por exemplo um turno de chat com RAG). [observabilidade](docs/07-producao/observabilidade/README.md)
- **Transcrição** — Conversão da fala de um áudio em texto, que depois entra no mesmo fluxo de chunking e busca. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Trecho citado** — Texto copiado da fonte que acompanha o ponteiro e que permite conferir a citação. [citacoes](docs/02-rag/citacoes/README.md)
- **Treino contrastivo** — Treino em que o modelo aproxima os vetores dos pares que se correspondem (imagem e sua descrição) e afasta os dos pares que não se correspondem. [rag-multimodal](docs/02-rag/rag-multimodal/README.md)
- **Truncamento** — Corte do texto que passa do limite de entrada do modelo, que passa a considerar só o início. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **TTFB** — *time to first byte*: tempo até o primeiro pedaço útil da resposta chegar ao consumidor (aqui, o primeiro delta exibido). [streaming](docs/05-custo-e-latencia/streaming/README.md)
- **TTL de cache** — Tempo de vida da entrada de cache (padrão 5 min na Anthropic) antes de expirar. [prompt-caching](docs/05-custo-e-latencia/prompt-caching/README.md)
- **Turno** — Uma passada completa pelo laço do agente: a saída do modelo e, se houver, a execução das tool calls que ela pediu. [agentes](docs/03-agentes/agentes/README.md)

## U

- **Upsert** — Operação que grava um ponto e, se já existir um com o mesmo id, o substitui. [vector-database](docs/02-rag/vector-database/README.md)

## V

- **Validators** — Módulos reutilizáveis que medem um risco específico (regex, toxicidade, PII) e passam ou falham a validação. [guardrails](docs/06-seguranca/guardrails/README.md)
- **Verificação e hooks** — Camada do harness que inspeciona ou interrompe o laço com código determinístico fora do modelo. [verificacao-e-hooks](docs/08-harness/verificacao-e-hooks/README.md)
- **Vetor** — Lista de números de ponto flutuante; no embedding, de tamanho fixo para cada modelo. [embeddings](docs/01-fundamentos/embeddings/README.md)
- **Vizinhos mais próximos** — Os vetores do índice que estão mais perto do vetor da pergunta; o número deles é o parâmetro `k`. [busca-vetorial](docs/02-rag/busca-vetorial/README.md)
- **Vocabulário** — Tabela fixa de todos os tokens que um tokenizador conhece, cada um com seu id numérico. [tokens](docs/01-fundamentos/tokens/README.md)

## W

- **Worker consumidor** — Processo que tira mensagens da fila no ritmo configurado. [filas-e-picos](docs/07-producao/filas-e-picos/README.md)
- **Workflow** — Sistema em que o modelo e as tools são orquestrados por caminhos de código definidos de antemão. [agentes](docs/03-agentes/agentes/README.md)

## Z

- **Zero-shot** — Uso do modelo só com uma instrução em linguagem natural, sem nenhum exemplo da tarefa. [prompting](docs/01-fundamentos/prompting/README.md)
