---
status: verificado
etapas_criticas: [prefixo estático, cache_control, escrita cache, leitura cache, requisição, resposta]
resumo_modulo: "Reaproveitar prefixos repetidos (system, tools, docs) com cache da API, cortando custo e tempo até processar a parte nova."
revisar_em: 2027-06-14
---

# Prompt caching

## Definição

**Prompt caching** é o recurso de APIs como a da Anthropic que armazena o processamento de um prefixo fixo do prompt (ferramentas, instruções de sistema e mensagens iniciais) para reutilizar em chamadas seguintes, reduzindo tempo e custo quando o mesmo bloco se repete. [[1]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) O cliente marca onde o prefixo termina com **cache_control** (campo da API que indica o que cachear; cache automático no topo da requisição ou breakpoints explícitos por bloco).

## Exemplo Real

Marina (cenário ilustrativo) atende milhares de tickets com o mesmo manual de políticas de 400 repetições da palavra “política” no system prompt — centenas de tokens aproximados por chamada. Sem cache, ela pagaria o system inteiro em cada uma das 50 chamadas de teste; com cache, a primeira grava o prefixo e as seguintes leem do cache.

Ela estima tokens com contagem manual (stdlib, ~0,75 palavras por token, sem tiktoken), via `make example` (Docker, 256 MB, sem rede, 2026-12-14). Multiplicadores da documentação Anthropic (2026-12-14, sujeitos a mudança): escrita do cache 5 min a 1,25× o input base; leitura a 0,1× o input base. [[4]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) [[5]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

```
tokens_system_aprox 533
tokens_user_aprox 10
chamadas 50
custo_sem_cache_usd 0.0543
custo_com_cache_usd 0.0076
economia_pct 86.1
```

A economia simulada é 86,1% no custo de input do exemplo — Marina pergunta o que precisa mudar no código real para isso valer.

## Como Funciona na Prática

O provedor monta o prompt na ordem `tools`, `system`, `messages` e cacheia tudo até o bloco marcado com `cache_control`. [[6]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) Na primeira requisição com aquele prefixo, o modelo processa o texto completo e grava a entrada de cache (cobrada como escrita). Nas seguintes, se o prefixo bate e o cache ainda é válido, a API reutiliza o estado e cobra leitura de cache em vez de input cheio. [[2]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

O **TTL de cache** (*time to live*, tempo de vida da entrada) padrão é cinco minutos, renovado a cada uso sem custo extra de renovação; há opção de uma hora com preço maior. [[3]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) Marina precisa alinhar cadência de chamadas: se os tickets chegam esporadicamente, o cache expira e ela volta a pagar escrita.

No código, ela coloca conteúdo estável (definições de tools, políticas, RAG fixo) no início e marca o fim do bloco reutilizável. A parte variável (mensagem do cliente) fica depois do breakpoint. O cache automático move o breakpoint para o último bloco elegível conforme a conversa cresce — útil em chats multi-turn.

O ganho de latência vem do mesmo mecanismo: menos trabalho repetido no prefixo. Isso se soma a [streaming](../streaming/README.md) (primeiro token mais cedo na parte nova) e independe de [escolha de modelo](../escolha-de-modelo/README.md), embora os multiplicadores empilhem com desconto de batch.

## Diagrama

![Prompt caching: prefixo marcado, primeira escrita, leituras seguintes reutilizam o cache até o TTL](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Prefixo estático:* tools, system e trechos repetidos.
- *cache_control:* marca o fim do prefixo cacheável.
- *Escrita cache:* primeira requisição com aquele prefixo.
- *Leitura cache:* chamadas seguintes dentro do TTL.
- *Requisição:* tokens novos (pergunta do usuário) sempre processados.
- *Resposta:* saída do modelo; custo de output não é cacheado.

## Trade-offs e Armadilhas Comuns

- Prefixo que muda a cada chamada (por exemplo system com timestamp) zera o hit rate.
- TTL de 5 min: tráfego lento perde cache entre tickets; avalie TTL de 1 h com preço 2× na escrita.
- Escrita custa 1,25×: uma única chamada isolada pode sair mais cara que sem cache.
- Contagem do exemplo é aproximada; em produção use o tokenizador do modelo.
- Plataformas nem sempre suportam o mesmo modo (Bedrock exige breakpoints explícitos segundo a documentação Anthropic).

## Termos Novos

- **Prompt caching** — reutilização de prefixos de prompt processados, cobrados com tarifas de escrita/leitura de cache.
- **cache_control** — campo da API que marca blocos ou ativa cache automático para definir o que entra no prefixo cacheável.
- **TTL de cache** — tempo de vida da entrada de cache (padrão 5 min na Anthropic) antes de expirar.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina tem 50 chamadas por hora com o mesmo system prompt. Ela deve priorizar prompt caching ou trocar para um modelo menor?

   *Resposta:* Prompt caching primeiro para o prefixo repetido: o exemplo mostra ~86% de economia no custo simulado de input mantendo o mesmo conteúdo de system. Trocar modelo ajuda na parte variável, mas não elimina reprocessar 533 tokens de system em cada chamada.

2. *Pergunta (falha ou armadilha):* O time inclui `data_utc` no system prompt para auditoria. O cache nunca acerta. O que o doc sugere?

   *Resposta:* Mover dados que mudam a cada requisição para depois do `cache_control` (mensagem do usuário ou bloco não cacheado). Prefixo que muda a cada chamada impede reutilização.

3. *Pergunta (número, limite ou caso novo):* Quais multiplicadores de preço a documentação cita para escrita (TTL 5 min) e leitura de cache?

   *Resposta:* Escrita 1,25× o preço base de input; leitura 0,1× o preço base de input (2026-12-14, sujeitos a mudança). [[4]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) [[5]](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

## Referências

1. Anthropic. *Prompt caching*, introdução. https://platform.claude.com/docs/en/build-with-claude/prompt-caching (acesso em 2026-12-14).
2. Anthropic. *Prompt caching*, How it works. https://platform.claude.com/docs/en/build-with-claude/prompt-caching (acesso em 2026-12-14).
3. Anthropic. *Prompt caching*, Cache lifetime. https://platform.claude.com/docs/en/build-with-claude/prompt-caching (acesso em 2026-12-14).
4. Anthropic. *Prompt caching*, Pricing (cache read). https://platform.claude.com/docs/en/build-with-claude/prompt-caching (acesso em 2026-12-14).
5. Anthropic. *Prompt caching*, Pricing (cache write). https://platform.claude.com/docs/en/build-with-claude/prompt-caching (acesso em 2026-12-14).
6. Anthropic. *Prompt caching*, ordem tools/system/messages. https://platform.claude.com/docs/en/build-with-claude/prompt-caching (acesso em 2026-12-14).