---
status: verificado
etapas_criticas: [tarefa, orquestrador, delegação, worker, síntese, contexto por agente, resposta]
resumo_modulo: "Multi-agente divide o trabalho: um orquestrador delega a workers com contextos menores em vez de um único laço inchado. Mostra orquestrador-workers, custo de coordenação e quando não fragmentar demais."
revisar_em: 2027-06-14
---

# Multi-agente

## Definição

**Multi-agente** descreve sistemas em que mais de um laço de [agente](../agentes/README.md) (ou mais de um papel automatizado) cooperam na mesma tarefa, em vez de um único modelo carregar todo o histórico e todas as tools. O padrão **orquestrador-workers** (orquestrador e trabalhadores) coloca um modelo central que quebra a tarefa, delega a workers e sintetiza o resultado; os subpassos não vêm pré-definidos como num [workflow](../workflows/README.md), e sim escolhidos pelo orquestrador conforme a entrada. [[1]](https://www.anthropic.com/research/building-effective-agents) [[2]](https://www.anthropic.com/research/building-effective-agents) Cada worker enxerga só o pedaço de contexto que recebeu, aliviando a [janela de contexto](../../01-fundamentos/janela-de-contexto/README.md), que é finita e enche com histórico e documentos. [[4]](https://platform.claude.com/docs/en/build-with-claude/context-windows)

## Exemplo Real

Marina (cenário ilustrativo) testou um orquestrador em regras que delega a dois workers: um consulta dados de pedido, outro redige a resposta — sem framework, só funções Python.

`make example F=.cache/examples/multi_agente.py` em 2026-12-14 (Python 3.11.15, stdlib, 256 MB, 1 CPU, sem rede):

```json
{"resposta": "Status: atrasado.", "delegations": ["pesquisa", "redacao"], "context_chars": 67, "workers": 2}
```

O orquestrador passou 67 caracteres acumulados entre pergunta e fatos, bem menos do que um único agente que reenviaria todo o histórico e todas as definições de tools a cada turno (como nos 845 tokens do card de agentes, ilustração de 2026-12-13). Dados sintéticos em memória; em produção cada worker seria um laço LLM separado com tools próprias.

## Como Funciona na Prática

O orquestrador leu “O pedido 6120 está atrasado?”, extraiu o código, delegou `pesquisa` e depois `redacao`. [[1]](https://www.anthropic.com/research/building-effective-agents) Esse encaixe serve quando o número de subpassos é imprevisível — diferente do roteamento fixo do workflow — mas ainda há estrutura de papéis. [[3]](https://www.anthropic.com/research/building-effective-agents) O worker de pesquisa devolveu JSON curto; o de redação só viu esse JSON, não a conversa inteira, simulando **contexto por agente** para evitar inflar a janela compartilhada. [[4]](https://platform.claude.com/docs/en/build-with-claude/context-windows)

O custo é coordenação: dois handoffs, latência serial e risco de perder nuance se o orquestrador resumir mal. Marina só adota multi-agente quando um agente único estoura contexto ou mistura tools demais; para status de pedido ela manteve o workflow do card anterior.

## Diagrama

![Multi-agente: tarefa chega ao orquestrador, delegação a workers com contexto próprio, síntese na resposta; risco de coordenação excessiva](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Tarefa:* pedido do usuário.
- *Orquestrador:* decide quais workers acionar.
- *Delegação:* mensagem ou subobjetivo por worker.
- *Worker:* executa papel (pesquisa, redação) com contexto limitado.
- *Síntese:* orquestrador ou worker final monta a resposta.
- *Contexto por agente:* cada worker recebe só o necessário.
- *Resposta:* texto entregue ao cliente.

## Trade-offs e Armadilhas Comuns

- Multi-agente não corrige modelo fraco: se um agente único erra, vários podem amplificar o erro.
- Orquestrador-workers exige confiança no planner; sem avaliação, delegações erradas são silenciosas. [[3]](https://www.anthropic.com/research/building-effective-agents)
- Cada worker extra é mais uma fila de tokens e tempo; meça antes de “especializar” demais.
- Compartilhar estado (pedido errado) exige contrato claro entre workers — ids, schema, ordem.

## Termos Novos

- **Multi-agente** — arquitetura com vários papéis ou laços cooperando numa tarefa.
- **Orquestrador-workers** — padrão em que um orquestrador delega dinamicamente a workers e sintetiza resultados.
- **Contexto por agente** — fatia de janela de contexto entregue a cada worker, em vez de um histórico monolítico.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão):* Quando Marina escolhe multi-agente em vez do workflow de status?

   *Resposta:* Quando o número de subpassos é imprevisível e um laço único incha contexto ou mistura tools, não para perguntas com roteamento fixo como “cadê meu pedido?”, onde o workflow basta.

2. *Pergunta (armadilha):* O que o orquestrador-workers compartilha com paralelização e o que é diferente?

   *Resposta:* Ambos usam várias chamadas, mas no orquestrador-workers os subpassos não são pré-definidos; o orquestrador decide conforme a entrada. [[2]](https://www.anthropic.com/research/building-effective-agents)

3. *Pergunta (número):* Quantos workers e quantos `context_chars` o exemplo registrou?

   *Resposta:* Dois workers e 67 `context_chars` na execução de 2026-12-14 (valores ilustrativos).

## Referências

1. Anthropic. *Orchestrator-workers*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
2. Anthropic. *Subtasks not pre-defined*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
3. Anthropic. *When to use orchestrator-workers*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
4. Anthropic. *Context windows*. https://platform.claude.com/docs/en/build-with-claude/context-windows (acesso em 2026-12-14).