---
status: verificado
etapas_criticas: [chunk com metadados, ponto no banco, filtro por plano, k vizinhos, upsert com vetor novo]
resumo_modulo: "O que um banco de vetores acrescenta a um índice na memória: guarda cada chunk como ponto (id, vetor e metadados), grava em disco, atualiza e apaga por id ou por filtro e filtra a busca pelos metadados. Mostra em 15 consultas o que muda filtrar antes ou depois da busca e por que trocar só o texto de um chunk, sem recalcular o vetor, deixa o ponto desatualizado."
revisar_em: 2027-06-12
---

# Vector database

## Definição

Um **banco de vetores** (*vector database*) é um sistema que guarda vetores junto de informações sobre cada um, grava tudo de forma durável e responde a buscas por similaridade, com a possibilidade de combinar a busca com condições sobre essas informações. No Qdrant, um banco de vetores dedicado, a unidade é o **ponto**: um registro com um vetor e, opcionalmente, um **payload** (a carga de dados que acompanha o vetor: os metadados do chunk, como o plano e a seção). [[1]](https://qdrant.tech/documentation/manage-data/points/) Os pontos ficam agrupados numa **coleção**, e é dentro de uma coleção que a busca por similaridade acontece. [[2]](https://qdrant.tech/documentation/manage-data/points/) O pgvector, uma extensão do Postgres (um banco de dados relacional), leva a mesma ideia para um banco que a equipe talvez já tenha: guardar os vetores junto do resto dos dados. [[3]](https://github.com/pgvector/pgvector) O "banco de vetores" pode, portanto, ser um serviço à parte ou uma extensão de um banco existente.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), tem o [índice de vetores](../busca-vetorial/README.md) de [chunks](../chunking/README.md) funcionando: 15 chunks, um por seção das políticas de três planos (Premium, Básico e Empresarial), num array do `numpy` na memória do processo. Para levar o assistente à produção, três coisas começam a incomodar. Reiniciar o processo apaga o array, e os 15 chunks precisam ser convertidos em vetores de novo. Quando a política do Premium mudar, ela terá de trocar um chunk sem refazer o resto. E o sistema sabe o plano do cliente logado, mas a pergunta "em quantos dias recebo o reembolso?" não cita o plano, e os três planos respondem com números diferentes.

Ela migra o índice para o Qdrant, e cada chunk vira um ponto com o vetor e os metadados:

```python
client = QdrantClient(path='qdrant-data')  # modo local: grava em disco, sem servidor
client.upsert(
    'politicas',
    points=[
        PointStruct(id=i, vector=vetores[i].tolist(), payload={'plano': plano, 'secao': secao, 'texto': texto})
        for i, (plano, secao, texto) in enumerate(chunks)
    ],
)
```

O experimento foi executado em 2026-12-14 na CPU, com Python 3.11.15, `sentence-transformers` 6.3.0, `torch` 2.15.0 e `qdrant-client` 1.20.1 no *modo local* (a mesma API, sem servidor; a documentação do cliente o indica para desenvolvimento, protótipo e teste). [[18]](https://github.com/qdrant/qdrant-client) Os vetores são do `bge-m3` (1024 números), normalizados. Os textos das políticas foram reescritos para este experimento, no formato do card de chunking (3 planos, 5 seções, um chunk por seção, com "Plano Premium > Reembolso:" na frente do texto), e por isso os números não batem com os dos cards anteriores. O reembolso sai em até 7 dias úteis no Premium, 14 no Básico e 30 no Empresarial; a cobrança cai nos dias 5, 10 e 15. Converter os 15 chunks em vetores levou 7,56 s, sem contar 3,4 s para carregar o modelo.

Marina escreveu 5 perguntas sem nome de plano (como assinar, cancelar, reembolso, dia da cobrança, suporte) e as fez para um cliente de cada plano, o que dá 15 consultas, cada uma com um chunk certo: o da seção perguntada, no plano do cliente. A busca simples, sem nenhuma condição, devolve a mesma lista para os três clientes. Para "como faço para assinar?", a ordem é Básico (0,6529), Premium (0,6379) e Empresarial (0,5783), seja quem for o cliente, e o primeiro lugar era do plano certo em apenas 5 das 15 consultas. A pergunta é como usar o plano do cliente na busca, e o que muda se a condição for aplicada antes ou depois dela.

## Como Funciona na Prática

O plano do cliente não está na pergunta, e não deveria estar: ele vem do cadastro. A documentação do Qdrant explica o papel do payload nesse caso: impor condições à busca é importante quando é impossível expressar no embedding todas as características do objeto, como estoque, localização ou faixa de preço. [[4]](https://qdrant.tech/documentation/concepts/filtering/) O plano é um caso desses, e por isso o chunk de Marina carrega `plano` no payload além de levá-lo no texto.

Há duas maneiras de aplicar a condição, e a literatura as nomeia. Na **pré-filtragem**, o sistema primeiro encontra todos os registros que passam na condição e só então busca por similaridade entre eles, comparando a pergunta com cada um. [[5]](https://arxiv.org/html/2403.04871) Na **pós-filtragem**, ele busca os mais próximos num índice aproximado e depois remove os resultados que não passam na condição. [[6]](https://arxiv.org/html/2403.04871) Marina rodou as duas nas 15 consultas, com `k` de 1 a 5. Na pós-filtragem, ela pediu `k` vizinhos sem condição e descartou os de outros planos; na pré-filtragem, passou a condição `plano == plano do cliente` à própria busca:

| `k` | Sem filtro: chunk certo entre os `k` | Pós-filtragem: resultados devolvidos (média) | Pós-filtragem: consultas sem resultado | Pré-filtragem: resultados devolvidos (média) | Pré-filtragem: chunk certo em 1º |
| --- | --- | --- | --- | --- | --- |
| 1 | 5 de 15 | 0,33 | 10 | 1,0 | 15 de 15 |
| 2 | 10 de 15 | 0,67 | 5 | 2,0 | 15 de 15 |
| 3 | 15 de 15 | 1,00 | 0 | 3,0 | 15 de 15 |
| 5 | 15 de 15 | 1,67 | 0 | 5,0 | 15 de 15 |

A pós-filtragem devolve, em média, `k` vezes a fração de pontos que passam na condição, e aqui um terço dos pontos é de cada plano. Com `k = 1`, o vizinho mais próximo era do plano certo em 5 das 15 consultas, e nas outras 10 a resposta ficou vazia: Marina pediu um chunk e recebeu nenhum. Com `k = 3`, o chunk certo sempre aparece, mas sozinho: a lista de três tem a mesma seção dos três planos, e o filtro deixa um. O prompt ganha um chunk quando ela pediu três, e se a resposta precisasse de uma segunda seção do mesmo plano, ela não estaria lá. Os autores do ACORN descrevem a causa: os vetores mais próximos da pergunta podem não passar na condição, e por isso a pós-filtragem costuma precisar ampliar o escopo da busca. [[7]](https://arxiv.org/html/2403.04871) A pré-filtragem devolveu `k` resultados em todas as consultas e acertou o chunk certo em primeiro lugar nas 15.

Isso não faz da pré-filtragem a resposta universal. Os mesmos autores dizem que essa abordagem escala mal, ficando ineficiente quando a condição deixa passar boa parte de uma base grande. [[8]](https://arxiv.org/html/2403.04871) Por isso um banco de vetores combina duas estruturas: segundo o Qdrant, um índice de vetores acelera a busca, e um **índice de payload** (construído sobre um campo do payload usado em filtros) acelera a filtragem. [[9]](https://qdrant.tech/documentation/concepts/indexing/) O pgvector oferece o mesmo raciocínio dentro do Postgres: um índice comum sobre a coluna do filtro dá busca exata e rápida em muitos casos, e índices exatos funcionam bem quando a condição deixa passar poucas linhas. [[10]](https://github.com/pgvector/pgvector) O README do pgvector tem ainda uma seção de problemas comuns sobre por que a consulta devolve menos resultados depois que se cria um índice HNSW, e a resposta aponta limites de quantos registros a busca visita. [[11]](https://github.com/pgvector/pgvector) O experimento de Marina mostra o efeito sobre a quantidade de resultados, não sobre o tempo: o modo local do cliente não mede o desempenho de um servidor, e nenhum tempo de busca foi comparado.

O que o array de Marina não tinha era sobreviver ao fim do processo. Ela fechou o cliente e abriu a mesma pasta em um processo novo, sem carregar o modelo: o banco abriu em 28,6 ms, tinha os 15 pontos com vetor e payload intactos, e uma busca com o vetor guardado do ponto 3 achou o próprio ponto, com pontuação 1,0. A pasta ocupa 168.532 bytes. Num servidor Qdrant, uma alteração é gravada primeiro num registro de escrita, e a partir daí o serviço não perde o dado nem se a máquina perder a energia. [[12]](https://qdrant.tech/documentation/manage-data/points/) O pgvector herda do Postgres a conformidade com ACID (o conjunto de garantias de transação de um banco relacional) e a recuperação a um ponto no tempo (voltar o banco a um instante anterior). [[13]](https://github.com/pgvector/pgvector) Perder o array custa converter tudo de novo, e esse custo cresce com o número de chunks.

A segunda queixa de Marina era trocar um chunk. A operação se chama **upsert** (de *update* e *insert*): grava o ponto, e se já existir um ponto com o mesmo id, ele é substituído. No Qdrant, o ponto antigo é apagado e o novo é inserido no lugar. [[14]](https://qdrant.tech/documentation/manage-data/points/) A tentação é atualizar só o campo `texto` do payload, e ela testou os dois caminhos com a política de suporte do Premium, que passou de "por e-mail" para "por chat 24 horas por dia", e a pergunta "o suporte tem chat 24 horas?":

| Etapa | Posição entre os 15 | Pontuação | Texto devolvido |
| --- | --- | --- | --- |
| Original (suporte por e-mail) | 1º | 0,6196 | por e-mail |
| Só o payload atualizado | 1º | 0,6196 | por chat 24 horas |
| Upsert com texto e vetor novos | 1º | 0,7186 | por chat 24 horas |

Atualizar só o texto mudou o que o modelo de linguagem vai ler, mas não o vetor, que continua o do texto antigo. A pontuação ficou exatamente igual (0,6196) enquanto o ponto diz outra coisa. Refazer o vetor de um único chunk levou 0,40 s e subiu a pontuação em 0,0990, uma diferença maior do que a de 0,0037 que, no card de [busca vetorial](../busca-vetorial/README.md), separou o chunk certo do errado. Aqui o chunk já era o primeiro nas duas versões, mas, numa base com outros chunks sobre atendimento, uma pergunta sobre chat poderia perdê-lo para um concorrente. Por fim, apagar também é por condição: o Qdrant aceita remover pontos por filtro, [[15]](https://qdrant.tech/documentation/manage-data/points/) e apagar `plano == Empresarial` levou a coleção de 15 para 10 pontos.

## Diagrama

![Como o banco de vetores funciona: um chunk com metadados vira um ponto no banco; a busca aplica o filtro por plano e devolve os k vizinhos, cujos ids viram os chunks do plano certo; um upsert com vetor novo substitui o ponto, e atualizar só o texto deixa o vetor velho; sem payload não há filtro, e filtrar depois da busca devolve menos de k resultados](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue um chunk de Marina da gravação até o prompt:

- *Chunk com metadados:* o texto da seção com o plano e a seção que o descrevem, antes de ir para o banco.
- *Ponto no banco:* o chunk vira um ponto, com id, vetor e payload, gravado em disco na coleção; sem o campo `plano` no payload (caixa vermelha abaixo), não há como filtrar depois.
- *Filtro por plano:* a condição `plano == plano do cliente` entra na própria busca, como pré-filtragem; aplicada depois dela (caixa abaixo), a lista pode voltar com menos de `k` resultados, ou vazia.
- *k vizinhos:* os `k` pontos mais próximos da pergunta entre os que passam no filtro.
- *Upsert com vetor novo:* a troca de um chunk grava texto e vetor juntos e substitui o ponto de mesmo id; atualizar só o texto (caixa vermelha acima) deixa o vetor do texto antigo.

## Trade-offs e Armadilhas Comuns

- Com 15 chunks, o array na memória continua suficiente, como o card de [busca vetorial](../busca-vetorial/README.md) mostrou. O banco compensa quando é preciso gravar em disco, atualizar por id, filtrar por metadados, apagar por condição ou ter mais de um processo lendo o mesmo índice. Ele também é mais uma peça para operar, ou, no pgvector, mais uma extensão no Postgres que a equipe já mantém.
- Texto e vetor de um chunk são uma unidade. Trocar só o texto deixou a pontuação em 0,6196 contra 0,7186 do upsert completo; trate qualquer edição de chunk como upsert, com o vetor recalculado, e a troca do modelo de embedding como motivo para recalcular tudo, como no card de [busca vetorial](../busca-vetorial/README.md).
- Filtrar depois de buscar devolve menos do que `k`, e pode devolver nada: com `k = 1`, 10 das 15 consultas ficaram vazias. Use o filtro como condição da própria busca e confira quantos resultados voltam, para não entregar ao prompt menos contexto do que o planejado.
- Filtros precisam de metadados que existam no ponto. Se `plano` não tivesse sido gravado no payload, não haveria o que filtrar sem reindexar tudo. O valor do filtro deve vir da sessão autenticada, e não do texto da pergunta, senão o cliente poderia pedir os chunks de outro plano.
- Os índices de payload devem existir antes da ingestão: a documentação do Qdrant recomenda criá-los antes de ingerir os dados [[16]](https://qdrant.tech/documentation/concepts/indexing/) e diz que, se forem criados depois, o índice HNSW precisa ser reconstruído para aproveitá-los. [[17]](https://qdrant.tech/documentation/concepts/indexing/)
- Os resultados valem para 15 pontos, 15 consultas e textos escritos pelo autor deste doc, num cliente no modo local. Eles mostram o comportamento do filtro e da atualização, que é o mesmo para qualquer banco, mas não dizem nada sobre velocidade ou escala, e este doc não compara bancos de vetores entre si.

## Termos Novos

- **Banco de vetores** — sistema que guarda vetores junto de metadados, grava de forma durável e responde a buscas por similaridade combináveis com condições sobre os metadados.
- **Ponto** — registro de um banco de vetores, formado por um identificador, um vetor e, opcionalmente, um payload.
- **Payload** — carga de dados que acompanha o vetor de um ponto: os metadados do chunk, como plano, seção e texto.
- **Coleção** — conjunto de pontos de um banco de vetores, dentro do qual a busca por similaridade acontece.
- **Upsert** — operação que grava um ponto e, se já existir um com o mesmo id, o substitui.
- **Pré-filtragem** — aplicar a condição sobre o payload antes da busca, de modo que a busca só considere os pontos que passam.
- **Pós-filtragem** — buscar os vizinhos mais próximos e só depois descartar os que não passam na condição, o que pode devolver menos de `k` resultados.
- **Índice de payload** — índice construído sobre um campo do payload usado em filtros, que acelera a filtragem.

## Quiz

1. *Pergunta (decisão):* Marina precisa usar o plano do cliente na busca. Ela deve filtrar antes ou depois da busca por similaridade?
   *Resposta:* Nos 15 testes dela, antes: a pré-filtragem devolveu `k` resultados em todas as consultas e pôs o chunk certo em primeiro lugar nas 15, para qualquer `k`; filtrar depois devolveu menos do que `k`, e nenhum resultado em 10 das 15 consultas com `k = 1`. A ressalva é que a pré-filtragem escala mal quando a condição deixa passar boa parte de uma base grande. [[8]](https://arxiv.org/html/2403.04871) Por isso o banco combina um índice de vetores com um índice de payload, [[9]](https://qdrant.tech/documentation/concepts/indexing/) e o experimento mostra a quantidade de resultados, não o tempo de busca.
2. *Pergunta (armadilha):* A política de suporte do Premium mudou, e Marina atualiza só o campo `texto` do payload do ponto. O que acontece com a busca, e qual é a forma correta de fazer a troca?
   *Resposta:* O modelo de linguagem passa a ler o texto novo, mas o vetor continua o do texto antigo, e a pontuação da pergunta ficou em 0,6196, igual à da versão original. A forma correta é um upsert com o texto e o vetor novos no mesmo id, que levou 0,40 s e subiu a pontuação para 0,7186. O ponto antigo é apagado e o novo é inserido no lugar. [[14]](https://qdrant.tech/documentation/manage-data/points/)
3. *Pergunta (número):* Com `k = 3`, quantos resultados cada abordagem de filtro devolveu em média? E com `k = 1`, em quantas das 15 consultas a pós-filtragem não devolveu nada, e o que isso significa para o prompt?
   *Resposta:* Com `k = 3`, a pós-filtragem devolveu em média 1,00 resultado e a pré-filtragem, 3,0. Com `k = 1`, a pós-filtragem ficou vazia em 10 das 15 consultas: o vizinho mais próximo era de outro plano e foi descartado, e o prompt chegaria sem chunk nenhum. Os autores do ACORN descrevem a causa: os vetores mais próximos podem não passar na condição, e a pós-filtragem costuma precisar ampliar o escopo da busca. [[7]](https://arxiv.org/html/2403.04871)

## Referências

1. Qdrant. *Points*, seção de abertura (ponto, vetor e payload). https://qdrant.tech/documentation/manage-data/points/ (acesso em 2026-12-14).
2. Qdrant. *Points*, seção de abertura (coleção). https://qdrant.tech/documentation/manage-data/points/ (acesso em 2026-12-14).
3. pgvector. *README*, abertura. https://github.com/pgvector/pgvector (acesso em 2026-12-14).
4. Qdrant. *Filtering*, seção de abertura. https://qdrant.tech/documentation/concepts/filtering/ (acesso em 2026-12-14).
5. Patel, L. et al. *ACORN: Performant and Predicate-Agnostic Search Over Vector Embeddings and Structured Data*, seção 1 Introduction (pré-filtragem). https://arxiv.org/html/2403.04871 (acesso em 2026-12-14).
6. Patel, L. et al. *ACORN*, seção 1 Introduction (pós-filtragem). https://arxiv.org/html/2403.04871 (acesso em 2026-12-14).
7. Patel, L. et al. *ACORN*, seção 1 Introduction (ampliar o escopo da busca). https://arxiv.org/html/2403.04871 (acesso em 2026-12-14).
8. Patel, L. et al. *ACORN*, seção 1 Introduction (custo da pré-filtragem). https://arxiv.org/html/2403.04871 (acesso em 2026-12-14).
9. Qdrant. *Indexing*, seção de abertura. https://qdrant.tech/documentation/concepts/indexing/ (acesso em 2026-12-14).
10. pgvector. *README*, seção Filtering. https://github.com/pgvector/pgvector (acesso em 2026-12-14).
11. pgvector. *README*, seção Troubleshooting (menos resultados com HNSW). https://github.com/pgvector/pgvector (acesso em 2026-12-14).
12. Qdrant. *Points*, seção de abertura (registro de escrita). https://qdrant.tech/documentation/manage-data/points/ (acesso em 2026-12-14).
13. pgvector. *README*, abertura (ACID e recuperação a um ponto no tempo). https://github.com/pgvector/pgvector (acesso em 2026-12-14).
14. Qdrant. *Points*, seção Upload Points, Named Vectors (ponto com id existente). https://qdrant.tech/documentation/manage-data/points/ (acesso em 2026-12-14).
15. Qdrant. *Points*, seção Delete Points (remoção por filtro). https://qdrant.tech/documentation/manage-data/points/ (acesso em 2026-12-14).
16. Qdrant. *Indexing*, seção Create a Payload Index (criar antes de ingerir). https://qdrant.tech/documentation/concepts/indexing/ (acesso em 2026-12-14).
17. Qdrant. *Indexing*, seção Create a Payload Index (reconstruir o HNSW). https://qdrant.tech/documentation/concepts/indexing/ (acesso em 2026-12-14).
18. Qdrant. *qdrant-client*, README, seção Local mode. https://github.com/qdrant/qdrant-client (acesso em 2026-12-14).
