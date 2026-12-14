---
status: verificado
etapas_criticas:
  [tool pede execução, política do sandbox, ambiente isolado, saída capturada, host valida, retorno ao modelo]
resumo_modulo: 'Sandbox isola execução de tools (allowlist, container ou workspace) para limitar dano quando o modelo erra ou é abusado.'
revisar_em: 2027-06-14
---

# Sandbox e ambiente

## Definição

**Sandbox e ambiente** é a camada do [harness](../anatomia-do-harness/README.md) que executa código ou comandos pedidos pelas [tools](../../03-agentes/tool-use/README.md) num **ambiente isolado**, com rede, filesystem e binários limitados, em vez de rodar no host da aplicação. [[2]](https://openai.github.io/openai-agents-python/) Complementa [permissões de tools](../../06-seguranca/permissoes-de-tools/README.md): mesmo com token válido, o processo não enxerga o disco inteiro. Agentes autônomos devem ser testados assim antes de produção. [[1]](https://www.anthropic.com/research/building-effective-agents)

## Exemplo Real

Rafa liberou a tool `run_shell` no copiloto interno (cenário ilustrativo). Sem sandbox, um `rm -rf /` seria catastrófico. Ele simulou allowlist em `.cache/examples/sandbox-e-ambiente.py` (2026-12-14, `make example`, Python 3.11.15, stdlib, 256 MB, 1 CPU, sem rede):

```json
[{"ok": true, "blocked": false, "stdout": "simulado:ls", "argv": ["ls"]}, {"ok": true, "blocked": false, "stdout": "simulado:cat", "argv": ["cat", "README.md"]}, {"ok": false, "blocked": true, "reason": "comando fora da allowlist do sandbox", "argv": ["curl", "http://evil.example"]}, {"ok": false, "blocked": true, "reason": "comando fora da allowlist do sandbox", "argv": ["rm", "-rf", "/"]}]
```

`ls` e `cat` passam; `curl` e `rm` falham com a mesma razão. Rafa pergunta: qual combinação de sandbox, escopos OAuth e hooks cobre esse risco?

## Como Funciona na Prática

Quando a tool pede execução, o harness consulta a **política do sandbox**: allowlist de binários, rede desligada, limites de CPU/RAM (como no runner de exemplos do Genesis). Comandos fora da lista nem chegam a um shell real — o mock devolve `blocked: true`.

No **ambiente isolado** de produção, containers Docker ou workspaces dedicados de sandbox agents oferecem filesystem separado e sessões retomáveis sem expor o laptop do operador. [[2]](https://openai.github.io/openai-agents-python/) [[3]](https://openai.github.io/openai-agents-python/) A documentação do Docker trata containers como primeira linha de isolamento entre processos. [[4]](https://docs.docker.com/engine/security/)

A saída capturada (stdout/stderr truncados) volta ao host, que valida tamanho e formato antes de devolver ao modelo — evitando que um log gigante entupe a janela.

O exemplo é allowlist em Python; produção empilha imagem mínima, usuário não-root, seccomp e [permissões de tools](../../06-seguranca/permissoes-de-tools/README.md) por escopo. A Anthropic associa sandbox a guardrails nos testes de agentes. [[1]](https://www.anthropic.com/research/building-effective-agents)

## Diagrama

![Sandbox: política filtra, ambiente isolado executa, host valida e devolve ao modelo](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Tool pede execução:* comando ou código solicitado pelo modelo.
- *Política do sandbox:* allowlist e quotas.
- *Ambiente isolado:* container ou workspace separado.
- *Saída capturada:* stdout/stderr limitados.
- *Host valida:* tamanho e formato.
- *Retorno ao modelo:* tool result sanitizado.

## Trade-offs e Armadilhas Comuns

- Sandbox sem allowlist de rede ainda exfiltra dados via DNS ou metadados de cloud — feche rede por padrão.
- Rodar `bash` com `-c` livre anula allowlist de argv[0] — parse o comando inteiro ou use API dedicada.
- Container compartilhado entre clientes mistura filesystem — uma sessão por tenant.
- Sandbox não substitui autorização OAuth: tool destrutiva ainda precisa escopo e confirmação humana.
- Valores `blocked` do mock são ilustrativos (2026-12-14).

## Termos Novos

- **Sandbox e ambiente** — camada do harness que executa tools com isolamento de processo, rede e disco.
- **Ambiente isolado** — runtime separado do host da aplicação onde comandos e código do agente rodam com limites.
- **Política do sandbox** — regras (allowlist, quotas, rede) aplicadas antes de executar uma tool.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Rafa deve confiar só em escopos OAuth ou também em sandbox para `run_shell`?

   *Resposta:* Os dois: OAuth limita o que o token pode pedir; o sandbox limita o que o processo consegue fazer no SO mesmo com tool autorizada. O doc mostra `curl` e `rm` bloqueados pela allowlist apesar de passarem pelo parser.

2. *Pergunta (falha ou armadilha):* Por que `cat README.md` passou mas `curl` não no JSON?

   *Resposta:* A allowlist do mock inclui o binário `cat` em argv[0]; `curl` não está na lista e retorna `blocked: true` com razão `comando fora da allowlist do sandbox`.

3. *Pergunta (número ou caso novo):* Quantos dos quatro comandos de teste foram bloqueados?

   *Resposta:* Dois — `curl` e `rm -rf /`; `ls` e `cat README.md` tiveram `ok: true`.

## Referências

1. Anthropic. *Building effective agents — sandboxed environments*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
2. OpenAI. *Agents SDK — isolated workspaces*. https://openai.github.io/openai-agents-python/ (acesso em 2026-12-14).
3. OpenAI. *Agents SDK — resumable sandbox sessions*. https://openai.github.io/openai-agents-python/ (acesso em 2026-12-14).
4. Docker. *Engine security*. https://docs.docker.com/engine/security/ (acesso em 2026-12-14).