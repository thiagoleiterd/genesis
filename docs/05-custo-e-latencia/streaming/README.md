---
status: verificado
etapas_criticas: [cliente, API streaming, SSE, delta de texto, interface, resposta completa]
resumo_modulo: "Entrega tokens conforme são gerados (SSE), melhorando a percepção de velocidade sem encurtar o tempo total de geração."
revisar_em: 2027-06-14
---

# Streaming

## Definição

**Streaming** é o modo em que a API de um modelo de linguagem devolve a resposta em pedaços, à medida que o texto (ou outros blocos) é gerado, em vez de esperar a mensagem inteira para enviar um único pacote HTTP. No ecossistema das APIs que seguem esse padrão, o transporte costuma ser **SSE** (*server-sent events*): o servidor mantém a conexão aberta e emite uma sequência de eventos nomeados com dados em JSON. [[1]](https://platform.claude.com/docs/en/build-with-claude/streaming)

## Exemplo Real

Lucas integra um chat de suporte num produto fictício e mede a experiência com requisições sem streaming: o front só pinta a resposta quando o JSON completo chega. Com uma resposta de dezessete “tokens” simulados (palavras, neste mock), o usuário espera cerca de 0,68 s olhando um spinner — mesmo que o modelo já esteja gerando desde o primeiro instante.

Para isolar o efeito sem chamar API externa, Lucas roda um script em Python 3.12 só com biblioteca padrão, via `make example` (Docker, 256 MB, 1 CPU, sem rede, 2026-12-14). O mock atrasa 40 ms por token:

```python
import time
from typing import Iterator


def mock_model_tokens(text: str, ms_per_token: float = 40.0) -> Iterator[str]:
    words = text.split()
    for i, word in enumerate(words):
        time.sleep(ms_per_token / 1000.0)
        yield word + (' ' if i < len(words) - 1 else '')


RESPOSTA = (
    'Para cancelar, acesse Configurações > Assinatura e clique em Cancelar. O reembolso leva até cinco dias úteis.'
)

# ... buffered espera o iterador inteiro; streaming registra o primeiro pedaço ...
```

Saída medida:

```
tokens_resposta 17
buffered_segundos_ate_texto_completo 0.683
streaming_ttfb_segundos 0.04
streaming_segundos_ate_texto_completo 0.684
textos_iguais True
ttfb_menor_que_buffered True
```

O tempo total de geração é praticamente o mesmo (0,683 s vs 0,684 s), mas o **TTFB** (*time to first byte*, aqui o instante até o primeiro pedaço útil na tela) cai de ~0,68 s para ~0,04 s. Lucas pergunta: streaming acelera o modelo ou só muda o que o usuário sente?

## Como Funciona na Prática

Sem streaming, o fluxo padrão de muitas APIs é gerar toda a saída e só então devolver uma resposta HTTP única. [[5]](https://platform.openai.com/docs/api-reference/streaming) O usuário de Lucas fica nesse buraco: a latência percebida é o tempo da resposta completa, não o tempo até o primeiro token.

Com `stream: true` (Anthropic) ou `stream=true` (OpenAI), o servidor passa a enviar eventos SSE conforme o modelo produz conteúdo. [[1]](https://platform.claude.com/docs/en/build-with-claude/streaming) Na API de mensagens da Anthropic, o roteiro típico começa em `message_start`, segue blocos com `content_block_start`, vários `content_block_delta` e `content_block_stop`, depois `message_delta` e fecha em `message_stop`. [[2]](https://platform.claude.com/docs/en/build-with-claude/streaming) Cada **delta de texto** (`text_delta`) carrega um fragmento que o cliente concatena na interface. [[3]](https://platform.claude.com/docs/en/build-with-claude/streaming)

No Chat Completions da OpenAI, os chunks também vêm como eventos SSE “somente dados”, mas cada pedaço traz um campo `delta` (por exemplo `content`) em vez da mensagem final. [[8]](https://platform.openai.com/docs/api-reference/streaming) O cliente de Lucas lê o stream em loop, atualiza o DOM a cada delta de texto e mede o TTFB quando o primeiro caractere aparece. O ganho do exemplo (0,04 s vs 0,68 s até algo legível) vem dessa entrega antecipada: a OpenAI descreve que streaming permite começar a processar o início da saída enquanto o resto ainda está sendo gerado. [[6]](https://platform.openai.com/docs/api-reference/streaming)

Isso não reduz o trabalho do modelo — no mock, ~17 × 40 ms continua ~0,68 s até o texto inteiro. Streaming ataca a *latência percebida* e evita timeouts em respostas longas (a documentação da Anthropic cita streaming interno para pedidos com `max_tokens` muito alto). O preço em tokens e o tempo de CPU do provedor permanecem ligados ao tamanho final da resposta; o que muda é quando o primeiro byte chega ao navegador.

O cliente precisa tratar o stream como provisório até um evento de conclusão. Na OpenAI, o texto streamado deve ser tratado como provisório até `response.completed` (ou equivalente no protocolo usado). [[7]](https://platform.openai.com/docs/api-reference/streaming) Interrupções, erros no meio do fluxo ou ausência de `message_stop`/`finish_reason` exigem marcar a resposta como incompleta, não como resposta final de negócio.

Erros também podem aparecer dentro do SSE — por exemplo `overloaded_error` na Anthropic — em vez de só como HTTP 5xx antes do corpo. [[4]](https://platform.claude.com/docs/en/build-with-claude/streaming) O SDK costuma encapsular isso; integrações manuais precisam encerrar o stream e mostrar retry.

## Diagrama

![Fluxo streaming: cliente pede stream, API abre SSE, deltas atualizam a interface e acumulam a resposta completa](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Cliente:* envia o pedido com `stream: true`.
- *API streaming:* aceita o modo streaming e mantém a conexão aberta.
- *SSE:* transporta a sequência de eventos nomeados.
- *Delta de texto:* cada fragmento vai para a tela e para o buffer da resposta.
- *Interface:* renderiza cedo e permite medir o TTFB percebido.
- *Resposta completa:* só é confiável após `message_stop` ou evento equivalente.

## Trade-offs e Armadilhas Comuns

- Não confundir TTFB com tempo total: o exemplo de Lucas mostra TTFB ~17× menor com streaming e tempo total igual; métricas de produto precisam dos dois.
- Texto parcial não é resposta final — só commite estado (salvar ticket, debitar quota) depois do evento de conclusão e de validações de negócio. [[7]](https://platform.openai.com/docs/api-reference/streaming)
- Moderação e segurança ficam mais difíceis quando o usuário já viu pedaços da saída; a OpenAI avisa que moderar completions parciais é mais difícil em produção. [[9]](https://platform.openai.com/docs/api-reference/streaming)
- Mesmo protocolo, eventos diferentes: Anthropic nomeia `content_block_delta`; OpenAI usa tipos como `response.output_text.delta`. O cliente deve ignorar eventos desconhecidos (a Anthropic pode adicionar tipos novos). [[2]](https://platform.claude.com/docs/en/build-with-claude/streaming)
- Este exemplo é mock (atraso fixo por palavra, sem rede, sem buffering HTTP real). Em produção entram TLS, proxies e renderização do front; o TTFB medido no servidor é menor que o que o usuário sente.

## Termos Novos

- **Streaming** — entrega incremental da resposta do modelo, em eventos, em vez de um único JSON no fim.
- **SSE** — *server-sent events*: conexão HTTP em que o servidor empurra eventos ao cliente em sequência.
- **TTFB** — *time to first byte*: tempo até o primeiro pedaço útil da resposta chegar ao consumidor (aqui, o primeiro delta exibido).
- **Delta de texto** — fragmento parcial de texto (ou de outro campo) enviado num evento de stream, para ser concatenado no cliente.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Lucas quer reduzir reclamações de “chat travado”. Ele pode comprar um modelo mais rápido ou ligar streaming no cliente existente. O que o doc recomenda como primeiro passo e por quê?

   *Resposta:* Ligar streaming primeiro, porque o exemplo mostra tempo total de geração quase igual (0,683 s vs 0,684 s) enquanto o TTFB cai de ~0,68 s para ~0,04 s. Streaming melhora a percepção sem encurtar o trabalho do modelo; um modelo mais rápido atacaria o tempo total, não só o spinner inicial.

2. *Pergunta (falha ou armadilha):* O front de Lucas salva a resposta no ticket assim que o primeiro delta chega. Que risco o doc aponta e qual evento deveria esperar?

   *Resposta:* Risco de tratar texto parcial como resposta final. O doc diz para só commitar estado depois do evento de conclusão (`response.completed` na OpenAI ou `message_stop` na Anthropic) e validações de negócio. [[7]](https://platform.openai.com/docs/api-reference/streaming)

3. *Pergunta (número, limite ou caso novo):* Com dezessete tokens simulados a 40 ms cada, qual TTFB e qual tempo até o texto completo o script mediu no modo streaming?

   *Resposta:* TTFB 0,04 s e tempo até o texto completo 0,684 s. O modo buffered só entrega após 0,683 s. Os valores vêm do mock em Docker (stdlib, sem API); em produção entram rede e renderização.

## Referências

1. Anthropic. *Streaming messages*, abertura. https://platform.claude.com/docs/en/build-with-claude/streaming (acesso em 2026-12-14).
2. Anthropic. *Streaming messages*, seção Event types. https://platform.claude.com/docs/en/build-with-claude/streaming (acesso em 2026-12-14).
3. Anthropic. *Streaming messages*, Text delta. https://platform.claude.com/docs/en/build-with-claude/streaming (acesso em 2026-12-14).
4. Anthropic. *Streaming messages*, Error events. https://platform.claude.com/docs/en/build-with-claude/streaming (acesso em 2026-12-14).
5. OpenAI. *Streaming API responses*, introdução. https://platform.openai.com/docs/api-reference/streaming (acesso em 2026-12-14).
6. OpenAI. *Streaming API responses*, Enable streaming. https://platform.openai.com/docs/api-reference/streaming (acesso em 2026-12-14).
7. OpenAI. *Streaming API responses*, Read the responses. https://platform.openai.com/docs/api-reference/streaming (acesso em 2026-12-14).
8. OpenAI. *Streaming API responses*, Stream a chat completion. https://platform.openai.com/docs/api-reference/streaming (acesso em 2026-12-14).
9. OpenAI. *Streaming API responses*, Moderation risk. https://platform.openai.com/docs/api-reference/streaming (acesso em 2026-12-14).