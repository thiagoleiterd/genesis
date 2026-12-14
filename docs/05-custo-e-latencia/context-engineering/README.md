---
status: verificado
etapas_criticas: [universo de dados, curadoria, janela limitada, resumo, requisição, modelo]
resumo_modulo: "Curar o que entra na janela a cada turno: menos tokens de alto sinal, resumos e carga just-in-time em agentes longos."
revisar_em: 2027-06-14
---

# Context engineering

## Definição

**Context engineering** é o conjunto de práticas para selecionar e manter, a cada turno de inferência, o melhor subconjunto de tokens — instruções, histórico, ferramentas e dados externos — dentro dos limites da janela do modelo, em vez de empilhar tudo o que existe. [[1]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) É a evolução do prompt engineering quando o sistema é um [agente](../../03-agentes/agentes/README.md) que roda em laço e acumula estado.

## Exemplo Real

O agente de Marina ganhou histórico de doze mensagens sintéticas, dump das specs de tools e system prompt longo (cenário ilustrativo). Montado o contexto bruto, a contagem aproximada dá 718 tokens; o limite de trabalho dela é 1200 tokens por turno — ainda cabe, mas o custo e a [degradação de contexto (context rot)](../../01-fundamentos/janela-de-contexto/README.md) já aparecem nos logs de qualidade.

Ela aplica compressão simulada com script stdlib (`make example`, Docker, 256 MB, sem rede, 2026-12-14): remove o dump das tools do system, resume mensagens antigas numa linha mock e mantém só as duas últimas trocas literais.

```
tokens_bruto 718
tokens_enxuto 384
reducao_pct 46.5
abaixo_limite True limite 1200
```

A redução é 46,5% sem estourar o limite. Marina quer saber se isso é só poda ou se muda como o agente raciocina.

## Como Funciona na Prática

Context engineering responde à pergunta “qual configuração de contexto maximiza o comportamento desejado?” [[1]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) Diferente de escrever um prompt uma vez, a curadoria volta a cada decisão do que enviar ao modelo. [[6]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)

A janela não é armazenamento gratuito: a Anthropic descreve o mesmo fenômeno de [context rot](../../01-fundamentos/janela-de-contexto/README.md) — conforme os tokens aumentam, a capacidade de recuperar informação daquele contexto cai. [[2]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) O contexto deve ser tratado como recurso finito com retornos decrescentes (**attention budget**). [[3]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) A meta é o menor conjunto de tokens de alto sinal que ainda permita acertar a tarefa. [[4]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)

No exemplo, a curadoria faz três movimentos clássicos: enxugar system/tools, resumir histórico antigo e preservar o turno atual intacto. Em produção o resumo seria outro modelo ou regras; aqui é string fixa para medir só o efeito de tamanho.

Outra alavanca é carga *just in time*: guardar identificadores (caminho, id de query) e puxar dados com tools só quando precisar, em vez de pré-carregar tudo no prompt. [[5]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) Isso conversa com [janela de contexto](../../01-fundamentos/janela-de-contexto/README.md) (limite físico) e com [prompt caching](../prompt-caching/README.md) (prefixos estáveis que se repetem).

Instruções de sistema ainda precisam ser claras e no “altitude certo” — nem if-else gigante nem vagueza. [[7]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) Context engineering não substitui bom system prompt; reduz ruído ao redor dele.

## Diagrama

![Context engineering: filtrar universo de dados, resumir se exceder janela, montar requisição ao modelo](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Universo de dados:* histórico, tools, RAG, memória.
- *Curadoria:* escolhe o que é relevante agora.
- *Janela limitada:* teto de tokens do modelo.
- *Resumo:* compactação do que não cabe ou é antigo.
- *Requisição:* pacote final enviado à API.
- *Modelo:* gera a próxima ação ou resposta.

## Trade-offs e Armadilhas Comuns

- Resumo agressivo apaga detalhes que importam no turno atual; validar com golden set.
- Tools demais competem por atenção e confundem roteamento — prefira conjunto mínimo viável.
- *Just in time* é mais lento que pré-carregar tudo; híbrido é comum (CLAUDE.md fixo + grep no repo).
- O exemplo usa contagem aproximada e resumo mock; produção exige evals de qualidade pós-compressão.

## Termos Novos

- **Context engineering** — curadoria iterativa dos tokens enviados ao modelo a cada turno.
- **Attention budget** — “orçamento de atenção” limitado do modelo ao processar muitos tokens.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina pode despejar todo o histórico do agente no prompt ou comprimir como no exemplo. O que o doc prioriza e qual trade-off?

   *Resposta:* Prioriza o menor conjunto de tokens de alto sinal. O exemplo reduz 46,5% dos tokens com resumo mock, mas resumo agressivo pode apagar detalhe — precisa validar em evals.

2. *Pergunta (falha ou armadilha):* O agente piorou em perguntas sobre mensagens antigas depois da compressão. Qual fenômeno o doc alerta que também ocorre mesmo sem compressão?

   *Resposta:* Context rot: com mais tokens no contexto, o modelo recupera pior a informação, mesmo antes de qualquer resumo. [[2]](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)

3. *Pergunta (número, limite ou caso novo):* Quantos tokens aproximados o script mediu antes e depois da compressão, e qual o limite de Marina?

   *Resposta:* 718 tokens brutos, 384 enxutos, limite 1200 tokens. Contagem aproximada com stdlib.

## Referências

1. Anthropic. *Effective context engineering for AI agents*, definição. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
2. Anthropic. *Effective context engineering*, context rot. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
3. Anthropic. *Effective context engineering*, finite resource. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
4. Anthropic. *Effective context engineering*, high-signal tokens. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
5. Anthropic. *Effective context engineering*, just in time. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
6. Anthropic. *Effective context engineering*, curation each turn. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
7. Anthropic. *Claude prompting best practices*, altitude do system prompt. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-14).