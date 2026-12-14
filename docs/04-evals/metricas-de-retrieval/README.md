---
status: verificado
etapas_criticas: [consulta, chunks ranqueados, relevancia rotulada, precision@k, recall@k, MRR, geracao separada]
resumo_modulo: "Métricas offline (precision@k, recall@k, MRR) medem se a busca traz os chunks certos e em que posição, separando falha de retrieval da geração no RAG."
revisar_em: 2027-06-12
---

# Métricas de retrieval

## Definição

**Métricas de retrieval** são medidas **offline** (calculadas em ambiente isolado antes do deploy) que comparam a lista de chunks que a busca devolve com um conjunto de ids rotulados como relevantes para cada consulta. [[1]](https://www.pinecone.io/learn/offline-evaluation/) As mais usadas em RAG são **precision@k** (fração dos k primeiros resultados que são relevantes), **recall@k** (fração dos relevantes totais que aparecem nos k primeiros) e **MRR** (*Mean Reciprocal Rank*, média do inverso da posição do primeiro hit relevante). [[2]](https://www.pinecone.io/learn/offline-evaluation/) [[4]](https://www.pinecone.io/learn/offline-evaluation/) [[5]](https://www.pinecone.io/learn/offline-evaluation/) Elas avaliam só o estágio de [busca vetorial](../../02-rag/busca-vetorial/README.md), não a qualidade do texto gerado.

## Exemplo Real

Marina (cenário ilustrativo) suspeita que o assistente inventa prazo de entrega porque o chunk errado entra no contexto. Ela montou três consultas de FAQ e, para cada uma, anotou quais ids de chunk (`c1`…`c8`) são relevantes, no mesmo estilo do [golden set](../golden-set/README.md). A busca devolve sempre o mesmo ranking `c1, c2, …, c8` (dados sintéticos para isolar a métrica).

Executado em 2026-12-14 com `make example F=.cache/examples/metricas-de-retrieval.py` (Python 3.11, 256 MB, 1 CPU, sem rede), com k = 3:

| Métrica | Consulta 1 | Consulta 2 | Consulta 3 | Média (P/R) |
| --- | --- | --- | --- | --- |
| Recall@3 | 0,25 | 0,25 | 0,00 | 0,1667 |
| Precision@3 | 0,3333 | 0,3333 | 0,00 | 0,2222 |

**MRR** agregando as três consultas: 0,5667 (o primeiro relevante aparece nas posições 2, 1 e 5 no ranking fixo). Por que recall@3 é baixo enquanto MRR parece razoável, e o que mudar na busca antes de mexer no prompt?

## Como Funciona na Prática

Quando um RAG responde mal, Marina precisa saber se o problema foi recuperar o trecho errado ou escrever em cima do trecho certo. Métricas offline respondem isso sem usuários reais. [[1]](https://www.pinecone.io/learn/offline-evaluation/) O pipeline separa a geração (modelo que redige) do estágio anterior: dada a consulta, quais chunks ranqueados saem do índice?

Para cada consulta, alguém do domínio rotula relevância — a lista de ids que um atendente usaria (no diagrama, relevância rotulada). No exemplo, a consulta 1 precisa de `c2, c4, c5, c7`, mas em k = 3 só `c2` aparece; recall@3 = 1/4 = 0,25. [[2]](https://www.pinecone.io/learn/offline-evaluation/) **Recall@k** pergunta quantos relevantes cabem na janela k; sobe quando k cresce, mas é ordem-insensível (a posição dentro dos k não muda a nota): devolver o único hit na posição 1 ou na posição k dá o mesmo recall. [[3]](https://www.pinecone.io/learn/offline-evaluation/)

**Precision@k** olha só os k devolvidos: quantos são relevantes? Na consulta 1, um hit em três (`c2`) dá precision@3 ≈ 0,33. [[6]](https://www.pinecone.io/learn/offline-evaluation/) Ragas chama a mesma ideia de **Context Precision** quando o objetivo é ranquear chunks relevantes acima dos irrelevantes; colocar um chunk ruim na primeira posição derruba a nota mesmo que o bom venha em seguida. [[7]](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/) [[8]](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/)

**MRR** é ordem-sensível e usa várias consultas: para cada uma, pega o inverso da posição do primeiro id relevante no ranking e tira a média. [[4]](https://www.pinecone.io/learn/offline-evaluation/) [[5]](https://www.pinecone.io/learn/offline-evaluation/) No ranking fixo, a consulta 2 acerta o primeiro relevante em c1 (recíproco 1,0) e puxa o MRR; a consulta 3 só acha `c5` na quinta posição (0,2). MRR não substitui recall quando você precisa de vários chunks na janela — se só o primeiro importa (FAQ curta), MRR basta; se o modelo lê top-5, precision@5 e recall@5 importam mais.

Ragas também oferece **Context Precision** por ids quando o rotulo é conjunto de `reference_context_ids`, alinhado ao rotulo por id do exemplo. [[10]](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/) Depois que a busca atinge meta nessas métricas, Marina volta ao golden set para medir a resposta final; métricas offline ainda devem ser complementadas com testes online em A/B. [[9]](https://www.pinecone.io/learn/offline-evaluation/)

O script usa oito ids e ranking idêntico em todas as consultas para ensinar as fórmulas; em produção viriam embeddings reais, mais consultas e k alinhado ao `top_k` do RAG.

## Diagrama

![Metricas de retrieval: consulta gera ranking; rotulos alimentam precision@k, recall@k e MRR; contexto segue para geracao em avaliacao separada](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Consulta:* pergunta que dispara a busca vetorial.
- *Chunks ranqueados:* lista ordenada de ids devolvida pelo índice.
- *Relevância rotulada:* ids que especialistas consideram corretos para aquela consulta.
- *Precision@k*, *Recall@k*, *MRR:* três leituras do mesmo ranking (cobertura na janela, precisão na janela, posição do primeiro hit).
- *Geração separada:* o modelo que escreve a resposta é avaliado em outra etapa; métricas de retrieval não substituem o golden set.

## Trade-offs e Armadilhas Comuns

- Recall@k alto com k = N esconde ranking ruim; não use recall sozinho como gate. [[3]](https://www.pinecone.io/learn/offline-evaluation/)
- MRR ignora relevance além do primeiro hit; ruim para recomendar vários trechos. [[4]](https://www.pinecone.io/learn/offline-evaluation/)
- Misturar nota de retrieval com nota de resposta confunde diagnóstico; mantenha a geração em avaliação separada.
- Rotulos de chunk desatualizados (FAQ mudou) derrubam métricas sem culpa do embedding.
- Context Precision no Ragas pode usar LLM; aqui o rotulo é por id humano, método mais barato quando ids são confiáveis. [[10]](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/)
- Oito chunks e três consultas ilustram o cálculo; Spotify cita recall e MRR em conjunto em escala real — amostra maior antes de bloquear deploy. [[9]](https://www.pinecone.io/learn/offline-evaluation/)

## Termos Novos

- **Métricas de retrieval** — medidas offline que comparam resultados ranqueados da busca com relevância rotulada por consulta.
- **Precision@k** — entre os k primeiros resultados devolvidos, quantos são relevantes.
- **Recall@k** — entre todos os relevantes da consulta, quantos aparecem nos k primeiros.
- **MRR** — média, sobre várias consultas, do inverso da posição do primeiro resultado relevante.
- **Context Precision** — métrica Ragas que penaliza chunks relevantes ranqueados abaixo dos irrelevantes.
- **Offline** — avaliação feita antes do deploy, sem tráfego de usuário real.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão):* Recall@3 médio é 0,1667 e MRR é 0,5667. Marina deve celebrar a busca?

   *Resposta:* Não só pelo MRR. Recall@3 médio mostra que a janela k = 3 cobre poucos dos ids relevantes nas três consultas; MRR pode estar alto porque o primeiro hit aparece cedo em algumas consultas, mas recall importa quando o modelo precisa de vários chunks. O doc diz para não usar recall sozinho com k muito grande e para separar avaliação de geração.

2. *Pergunta (armadilha):* Por que o mesmo ranking fixo dá recall@3 = 0,25 na consulta 1 mas MRR contribui com 0,5?

   *Resposta:* Recall@3 conta quantos dos quatro relevantes (`c2,c4,c5,c7`) aparecem nos três primeiros: só `c2`, daí 1/4. MRR usa o inverso da posição do primeiro relevante: `c2` está na posição 2, recíproco 0,5. Recall é ordem-insensível dentro dos k; MRR é ordem-sensível. [[3]](https://www.pinecone.io/learn/offline-evaluation/) [[4]](https://www.pinecone.io/learn/offline-evaluation/)

3. *Pergunta (número):* Com k = 3, qual precision@3 na consulta 1 e quantas consultas têm recall@3 zero?

   *Resposta:* Na consulta 1, precision@3 é 0,3333 (um relevante em três slots). Recall@3 é 0,00 só na consulta 3; nas consultas 1 e 2 é 0,25 cada, média 0,1667 na tabela do Exemplo Real.

## Referências

1. Laura Carnevali (Pinecone). *Evaluation Measures in Information Retrieval*. https://www.pinecone.io/learn/offline-evaluation/ (acesso em 2026-12-14).
2. Laura Carnevali (Pinecone). *Evaluation Measures in Information Retrieval*. https://www.pinecone.io/learn/offline-evaluation/ (acesso em 2026-12-14).
3. Laura Carnevali (Pinecone). *Evaluation Measures in Information Retrieval*. https://www.pinecone.io/learn/offline-evaluation/ (acesso em 2026-12-14).
4. Laura Carnevali (Pinecone). *Evaluation Measures in Information Retrieval*. https://www.pinecone.io/learn/offline-evaluation/ (acesso em 2026-12-14).
5. Laura Carnevali (Pinecone). *Evaluation Measures in Information Retrieval*. https://www.pinecone.io/learn/offline-evaluation/ (acesso em 2026-12-14).
6. Laura Carnevali (Pinecone). *Evaluation Measures in Information Retrieval*. https://www.pinecone.io/learn/offline-evaluation/ (acesso em 2026-12-14).
7. Ragas. *Context Precision*. https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/ (acesso em 2026-12-14).
8. Ragas. *Context Precision*. https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/ (acesso em 2026-12-14).
9. Laura Carnevali (Pinecone). *Evaluation Measures in Information Retrieval*. https://www.pinecone.io/learn/offline-evaluation/ (acesso em 2026-12-14).
10. Ragas. *Context Precision*. https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/ (acesso em 2026-12-14).