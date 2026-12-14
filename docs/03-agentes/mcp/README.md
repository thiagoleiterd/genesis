---
status: verificado
etapas_criticas: [host, cliente MCP, handshake, tools/list, mapear schema, tools/call, resultado ao modelo]
resumo_modulo: "MCP padroniza como um host expõe tools de servidores externos via JSON-RPC: handshake, tools/list, mapeamento de schema para o modelo e tools/call. Mostra o laço com mock stdio, a diferença para tool use embutida e os riscos de executar código remoto."
revisar_em: 2027-06-14
---

# MCP

## Definição

**MCP** (Model Context Protocol, protocolo de contexto para modelos) é um padrão aberto que define como uma aplicação de IA — o **host** — conversa com um **servidor MCP** que oferece dados, tools (no sentido do [tool use](../tool-use/README.md)) e modelos de prompt por meio de mensagens JSON-RPC (JSON com id de requisição e método, no formato da especificação JSON-RPC 2.0) em um transporte como stdio ou HTTP. [[1]](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro) [[2]](https://modelcontextprotocol.io/specification/2026-07-28) No papel de conector dentro do host fica o **cliente MCP**; juntos, host, cliente e servidor separam “quem chama o modelo” de “quem implementa a integração”. [[3]](https://modelcontextprotocol.io/specification/2026-07-28) O ganho prático é escrever o servidor uma vez — por exemplo, expor `consultar_pedido` — e reutilizá-lo em qualquer host compatível, em vez de reimplementar o mesmo conector para cada IDE ou agente, no mesmo espírito em que o tool use padroniza a chamada no lado do modelo, mas não o lado do sistema externo. [[13]](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro)

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards de [tool use](../tool-use/README.md) e [agentes](../agentes/README.md) (cenário ilustrativo), já tinha `consultar_pedido` como função Python dentro do monólito. O parceiro de logística ofereceu um pacote separado com as mesmas consultas, e ela quer plugá-lo no assistente sem copiar código nem reescrever schemas à mão para cada fornecedor de modelo. Ela simulou um servidor MCP mínimo em memória — sem subprocesso real nem rede — que fala o dialeto de **handshake** (fase inicial de versão e capacidades) legado `2025-11-25` (negociação na fase `initialize`, ainda usada por servidores *dual-era* enquanto a revisão `2026-07-28` migra metadados para cada requisição).

O script `.cache/examples/mcp.py` rodou em 2026-12-14 com `make example F=.cache/examples/mcp.py` (Python 3.11.15, só biblioteca padrão, 256 MB, 1 CPU, 60 s, sem rede). Ele trocou quatro mensagens JSON-RPC: `initialize`, `notifications/initialized`, `tools/list` e `tools/call` com `pedido_id` 6120. A saída foi:

```json
{"protocol": "2025-11-25", "jsonrpc_requests": 3, "bytes_on_wire": 424, "mapped_tools": 1, "call_ok": true, "result_status": "atrasado", "reject_before_initialized": 1}
```

Ou seja, três pedidos com `id` (initialize, list, call), 424 bytes somados nas linhas enviadas, uma tool mapeada para o formato de function calling do card anterior, e o status `atrasado` devolvido corretamente. O mock recusou um `tools/list` antes do `initialized` (`reject_before_initialized: 1`); na especificação legada o cliente não deve enviar outros pedidos além de ping antes da resposta ao `initialize`, e deve enviar `notifications/initialized` só depois. [[5]](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) [[6]](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) Em produção, o servidor seria um processo filho no transporte stdio (linhas JSON-RPC nos fluxos padrão) [[4]](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports) ou um endpoint HTTP; aqui tudo ficou em funções Python para medir o protocolo sem manter processo vivo.

Marina ficou com duas perguntas: o que o host faz entre `tools/list` e a resposta do modelo, e por que MCP vale o esforço em vez de mais uma API REST embutida no código.

## Como Funciona na Prática

O host de Marina segue o mesmo laço de tool use, mas a lista de tools vem do fio MCP. Depois que o cliente MCP negocia a sessão, ele envia `tools/list`; o servidor devolve definições com `name`, `description` e **inputSchema** (schema JSON dos parâmetros de entrada da tool). [[7]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) O host copia cada `inputSchema` para o campo `parameters` do formato que o modelo já entende — no experimento, uma função `mcp_tool_to_openai` fez isso para a única tool `consultar_pedido`. Quando o modelo emite uma tool call com esse nome, o host não executa Python local: ele encaminha `tools/call` com `name` e `arguments`, e o servidor MCP devolve `content` (no mock, um JSON em texto). [[8]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) Esse texto entra no histórico como tool result (o papel de resultado de tool do card de tool use), e o laço do [agente](../agentes/README.md) continua.

A ordem do handshake legado importou no mock. O cliente abriu a sessão legada com `initialize` informando `protocolVersion` e capacidades; o servidor respondeu com `capabilities.tools` na mesma troca obrigatória de abertura. [[5]](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) Só então o cliente enviou `notifications/initialized` — uma notificação sem `id`, que não espera resposta — e passou para `tools/list`. [[6]](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) Tentar listar tools antes desse ponto reproduziu o erro esperado. Na revisão moderna `2026-07-28`, muitos servidores novos negociam versão e capacidades em cada requisição via campos `_meta` e podem expor `server/discover` sem sessão longa; hosts *dual-era* tentam o caminho moderno no stdio e caem no `initialize` quando o servidor só fala o dialeto antigo. O experimento ficou no legado porque o mock cabe inteiro num script de laboratório; o mecanismo de listar e chamar tools é o mesmo depois que a sessão está pronta.

Do ponto de vista do modelo, MCP não muda a gramática da tool call: ele ainda escolhe nome e argumentos. A especificação diz que tools MCP são model-controlled (controladas pelo modelo), ou seja, descobertas e invocadas automaticamente conforme o contexto, embora cada produto possa mudar a interface. [[10]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) Isso não elimina risco: tools são execução arbitrária de código no servidor MCP, e anotações sobre o comportamento da tool vindas de servidores não confiáveis devem ser tratadas como não confiáveis. [[12]](https://modelcontextprotocol.io/specification/2026-07-28) A mesma página recomenda humano no loop com possibilidade de negar invocações — confirmação em UI antes de ações sensíveis — assunto do card human-in-the-loop deste módulo. [[9]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

Marina comparou custos. Integrar o parceiro só via REST dentro do monólito teria sido uma rota HTTP e um schema próprio; com MCP, ela mantém 424 bytes de protocolo no experimento mínimo, mas ganha a mesma tool em qualquer host que já fale MCP, alinhado ao argumento de “conectar uma vez, reutilizar em vários clientes”. [[13]](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro) O preço é operacional: processo filho ou serviço remoto, negociação de versão, observar falhas de handshake e mapear `tools/list` sempre que o servidor emitir `listChanged` (capacidade opcional que avisa mudança na lista). [[7]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) Para uma única função interna, MCP é excesso; para o conector da logística usado também no IDE de suporte e no agente de plantão, o padrão evita três implementações divergentes.

Além de tools, servidores MCP podem expor resources (dados legíveis pelo host) e prompts (modelos de mensagem), [[2]](https://modelcontextprotocol.io/specification/2026-07-28) [[11]](https://modelcontextprotocol.io/specification/2026-07-28) mas o fluxo do assistente de Marina hoje só precisa de tools. Ela deixou resources de fora do mock e do diagrama para não misturar leitura passiva com execução — no produto real, um resource de política de devolução poderia alimentar o contexto sem virar tool call.

## Diagrama

![MCP: o host orquestra o cliente MCP, que faz handshake JSON-RPC com o servidor, lista tools, mapeia inputSchema para o prompt, o modelo escolhe a tool, o cliente envia tools/call e o content volta ao modelo; riscos de versão incompatível e servidor não confiável](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O fluxo segue Marina plugando o servidor da logística:

- *Host:* a aplicação que chama o modelo e decide quando listar ou invocar tools MCP.
- *Cliente MCP:* envia as mensagens JSON-RPC (no produto, muitas vezes via stdio) e traduz respostas para o host.
- *Handshake:* negocia versão e capacidades antes de qualquer `tools/list` na sessão legada.
- *tools/list:* descobre as tools e seus `inputSchema` no servidor.
- *Mapear schema:* copia cada schema para o formato de tool calling que o modelo já usa.
- *tools/call:* executa a tool no servidor quando o modelo pede; o retorno é `content` textual.
- *Resultado ao modelo:* entra no histórico como tool result e fecha ou continua o laço do agente.

## Trade-offs e Armadilhas Comuns

- MCP resolve integração repetida entre hosts, não substitui bom desenho de tools: nomes claros, `inputSchema` fechado e descrições honestas continuam valendo como no card de tool use. Servidores devem responder `tools/list` de forma estável quando a lista não mudou, para o host cachear e economizar tokens ao montar o prompt. [[7]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- Versão de protocolo quebra na prática: cliente e servidor precisam concordar em `protocolVersion` no legado ou em `_meta` no moderno; um host só moderno contra servidor só legado falha sem fallback. Teste o handshake antes de confiar em produção.
- Tratar MCP como “só mais uma REST” ignora segurança: o servidor executa código no ambiente dele; hosts devem consentimento explícito, escopos por tool e auditoria. [[12]](https://modelcontextprotocol.io/specification/2026-07-28) [[9]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- Mapear `inputSchema` direto para o schema do modelo é conveniente, mas campos MCP extras (títulos, ícones, anotações) podem não ter equivalente — ignore no prompt o que o modelo não precisa.
- Subir dezenas de servidores MCP “porque existe conector pronto” aumenta superfície de ataque e latência de `tools/list`; prefira poucos servidores bem mantidos, como sugere a disciplina de agentes simples no card de agentes.
- O experimento usa handshake `2025-11-25` em memória; números (424 bytes, três requests) são ilustrativos e podem mudar com versão, compressão HTTP ou tools adicionais (valores sujeitos a mudança a partir de 2026-12-14).

## Termos Novos

- **MCP** — protocolo aberto (JSON-RPC) para hosts de IA consumirem tools, resources e prompts de servidores externos padronizados.
- **Host** — aplicação de IA (IDE, agente, chat) que inicia a conexão MCP e orquestra o modelo.
- **Cliente MCP** — componente dentro do host que fala o protocolo com um servidor MCP.
- **Servidor MCP** — processo ou serviço que expõe capabilities (tools, resources, prompts) pelo protocolo.
- **Handshake** — fase inicial em que cliente e servidor concordam versão e capacidades antes das chamadas operacionais (no legado, `initialize` + `notifications/initialized`).
- **inputSchema** — schema JSON dos parâmetros de uma tool MCP, mapeado pelo host para o formato de tool calling do modelo.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina poderia manter só uma função REST no monólito em vez de MCP para o conector da logística. Quando MCP compensa no cenário dela?

   *Resposta:* Para uma única função interna, MCP é excesso; compensa quando o mesmo servidor será reutilizado em vários hosts compatíveis (assistente, IDE, agente de plantão), evitando três implementações de conector. O custo operacional é processo ou serviço remoto, handshake e manter `tools/list` quando a lista muda. [[13]](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro)

2. *Pergunta (falha ou armadilha):* O que mudaria na narrativa de segurança se Marina confiasse cegamente no campo `description` de tools vindas de um servidor MCP desconhecido?

   *Resposta:* Ela ignoraria que tools são execução arbitrária no ambiente do servidor e que anotações de comportamento de servidores não confiáveis devem ser tratadas como não confiáveis; o host ainda deveria consentimento explícito, UI clara e possibilidade de negar invocações sensíveis. [[12]](https://modelcontextprotocol.io/specification/2026-07-28) [[9]](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

3. *Pergunta (número ou limite):* Quantos pedidos JSON-RPC com `id` o experimento de Marina contou e quantos bytes somou nas linhas enviadas?

   *Resposta:* Três pedidos com `id` (initialize, tools/list, tools/call), mais a notificação `notifications/initialized` sem `id`, totalizando 424 bytes nas linhas do mock em 2026-12-14, valores ilustrativos sujeitos a mudança.

## Referências

1. Model Context Protocol. *What is the Model Context Protocol (MCP)?* https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro (acesso em 2026-12-14).
2. Model Context Protocol. *Specification — Overview*. https://modelcontextprotocol.io/specification/2026-07-28 (acesso em 2026-12-14).
3. Model Context Protocol. *Specification — Overview (Hosts)*. https://modelcontextprotocol.io/specification/2026-07-28 (acesso em 2026-12-14).
4. Model Context Protocol. *Transports — Overview*. https://modelcontextprotocol.io/specification/2026-07-28/basic/transports (acesso em 2026-12-14).
5. Model Context Protocol. *Lifecycle — Initialization*. https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle (acesso em 2026-12-14).
6. Model Context Protocol. *Lifecycle — initialized notification*. https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle (acesso em 2026-12-14).
7. Model Context Protocol. *Tools — Listing Tools*. https://modelcontextprotocol.io/specification/2026-07-28/server/tools (acesso em 2026-12-14).
8. Model Context Protocol. *Tools — Calling Tools*. https://modelcontextprotocol.io/specification/2026-07-28/server/tools (acesso em 2026-12-14).
9. Model Context Protocol. *Tools — User Interaction Model*. https://modelcontextprotocol.io/specification/2026-07-28/server/tools (acesso em 2026-12-14).
10. Model Context Protocol. *Tools — model-controlled*. https://modelcontextprotocol.io/specification/2026-07-28/server/tools (acesso em 2026-12-14).
11. Model Context Protocol. *Specification — Tools feature*. https://modelcontextprotocol.io/specification/2026-07-28 (acesso em 2026-12-14).
12. Model Context Protocol. *Specification — Tool Safety*. https://modelcontextprotocol.io/specification/2026-07-28 (acesso em 2026-12-14).
13. Model Context Protocol. *What is MCP — standardized connection*. https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro (acesso em 2026-12-14).