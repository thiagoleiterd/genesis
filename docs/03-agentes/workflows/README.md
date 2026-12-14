---
status: verificado
etapas_criticas: [mensagem, roteamento, passo determinístico, passo com modelo, log de eventos, retry, resposta]
resumo_modulo: "Workflow fixa os passos em código e usa o modelo só onde o texto importa: roteamento, consultas determinísticas, redação e retry por passo com log replayável. Contrasta com o laço do agente e abre espaço para execução durável."
revisar_em: 2027-06-14
---

# Workflows

## Definição

Este card aprofunda o workflow já definido no card de [agentes](../agentes/README.md): o modelo e as tools seguem caminhos de código definidos antes da execução, em vez de o modelo decidir o próximo passo a cada turno. [[1]](https://www.anthropic.com/research/building-effective-agents) O código escolhe a ordem, os ramos e onde vale uma chamada ao modelo; o LLM entra em passos pontuais (classificar, redigir, avaliar), enquanto consultas e regras ficam em funções determinísticas. [[2]](https://www.anthropic.com/research/building-effective-agents) Em produção, engines como Temporal ou Cloudflare Workflows tratam cada passo como unidade durável, com histórico e **retry** (nova tentativa automática) por falha. [[5]](https://docs.temporal.io/workflows) [[8]](https://developers.cloudflare.com/workflows/)

## Exemplo Real

Marina, da loja virtual (cenário ilustrativo), voltou ao assistente que no card de agentes abria chamado no pedido errado. Para perguntas do tipo “cadê meu pedido?”, ela desenhou um workflow de roteamento: classificar a mensagem em código, consultar o pedido sem modelo e só então chamar um passo de redação que simula uma chamada LLM com template fixo.

O script `.cache/examples/workflows.py` rodou em 2026-12-14 com `make example F=.cache/examples/workflows.py` (Python 3.11.15, biblioteca padrão, 256 MB, 1 CPU, 60 s, sem rede). Para “Cadê meu pedido 6120?”, a saída foi:

```json
{"resposta": "Pedido 6120: status atrasado, previsão 2026-12-20.", "model_calls": 1, "retries": 2, "steps": 3, "log": ["consultar_pedido:fail@1", "consultar_pedido:ok@2", "redigir_resposta:ok@1"]}
```

Ou seja, uma chamada ao “modelo” (template), três registros de passo e duas tentativas contadas no passo `consultar_pedido` depois de um erro simulado de API. No mesmo cenário, o laço agêntico do card anterior usou dois turnos e 845 tokens de entrada na consulta simples; aqui o caminho é fixo e testável. O experimento guarda um log em memória, não um motor durável real.

## Como Funciona na Prática

Marina implementou o padrão de **roteamento** da Anthropic: classificar a entrada e direcionar para um subprocesso especializado. [[3]](https://www.anthropic.com/research/building-effective-agents) A função `classificar` manda “reembolso” para outro fluxo e mensagens com dígitos para o ramo `status`. No ramo status, `consultar_pedido` é código puro — equivalente a uma Activity do Temporal, isto é, trabalho externo cujo resultado entra no histórico sem repetir na replay. [[7]](https://docs.temporal.io/workflows) Se a consulta falha, `run_step` tenta de novo até o limite; Cloudflare descreve o mesmo espírito como retries automáticos por passo. [[8]](https://developers.cloudflare.com/workflows/) Só depois do dado confirmado o passo `redigir_resposta` incrementa `model_calls`, economizando modelo onde o texto é formulaico.

O **log de eventos** da execução funciona como um histórico em miniatura do Temporal: cada passo registra nome, tentativa e sucesso, permitindo inspecionar “consultar_pedido:fail@1” antes do ok na tentativa 2. [[6]](https://docs.temporal.io/workflows) Em um motor durável, esse log viveria no serviço de workflows e sobreviveria a reinícios por anos; [[5]](https://docs.temporal.io/workflows) no mock, perder o processo apaga tudo — a diferença que importa para Marina é poder retomar no passo que falhou em vez de reiniciar o agente do zero.

Comparar com agente: quando os passos são conhecidos, workflows dão previsibilidade e consistência; agentes servem quando o número de passos é imprevisível. [[2]](https://www.anthropic.com/research/building-effective-agents) Marina ainda usa agente para “meu pacote chegou amassado, o que faço?” — diálogo aberto — mas fixou workflow para status e reembolso encaminhado. A regra da Anthropic de começar pelo mais simples [[4]](https://www.anthropic.com/research/building-effective-agents) vira política do time: novo pedido de negócio vira função e teste unitário; só vira nó de modelo se o texto precisar de tom ou síntese.

Cloudflare mostra o próximo degrau: `step.waitForEvent` pausa dias até um humano aprovar — ponte para o card human-in-the-loop do módulo. [[9]](https://developers.cloudflare.com/workflows/) Marina anotou isso para chamados que abrem reembolso, mas deixou fora do exemplo para não misturar aprovação com retry técnico.

## Diagrama

![Workflow de suporte: mensagem entra, roteamento escolhe o ramo, passos determinísticos consultam dados, passo com modelo redige, falhas disparam retry registrado no log de eventos e a resposta sai ao cliente](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Mensagem:* texto do cliente chegando ao orquestrador em código.
- *Roteamento:* classificação fixa (status, reembolso, geral) escolhe o ramo.
- *Passo determinístico:* consultas e regras sem LLM, com resultado objetivo.
- *Passo com modelo:* redação ou julgamento onde o texto importa.
- *Log de eventos:* cada tentativa fica registrada para debug e replay.
- *Retry:* nova tentativa no mesmo passo após falha transitória.
- *Resposta:* texto final devolvido ao cliente.

## Trade-offs e Armadilhas Comuns

- Workflow errado para tarefa aberta vira árvore de `if` gigante; se o modelo precisa improvisar passos, volte ao agente ou use orquestrador-workers, não routing rígido. [[2]](https://www.anthropic.com/research/building-effective-agents)
- Esconder lógica em framework sem entender o laço dificulta debug — a Anthropic recomenda APIs diretas quando possível. [[4]](https://www.anthropic.com/research/building-effective-agents)
- Retry sem idempotência em passos com efeito colateral (abrir chamado duas vezes) é perigoso; combine retry só em leituras ou use chaves de deduplicação.
- Nem todo passo precisa de LLM: cada chamada evitada é latência e custo a menos, como os 845 contra 460 tokens citados no card de agentes para consulta simples (números ilustrativos de 2026-12-13, sujeitos a mudança).
- Durabilidade real exige motor (Temporal, Cloudflare Workflows, etc.); um script Python em memória não substitui observabilidade e replay de produção. [[5]](https://docs.temporal.io/workflows)

## Termos Novos

- **Roteamento** — padrão que classifica a entrada e encaminha para subprocessos especializados.
- **Log de eventos** — registro ordenado do que cada passo fez, base para replay e auditoria.
- **Retry** — nova tentativa automática de um passo após falha, sem reiniciar o fluxo inteiro.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Por que Marina preferiu workflow em vez de agente para “cadê meu pedido 6120?”?

   *Resposta:* Os passos são conhecidos (classificar, consultar, redigir), então código fixo dá previsibilidade e só uma chamada ao modelo no exemplo, contra dois turnos e mais tokens no laço agêntico do card de agentes. Agentes ficam para diálogo aberto em que o número de passos é imprevisível. [[2]](https://www.anthropic.com/research/building-effective-agents)

2. *Pergunta (falha ou armadilha):* O que acontece se Marina habilitar retry automático no passo que abre chamado com efeito colateral?

   *Resposta:* Uma falha seguida de retry pode duplicar a ação no mundo real; retry deve ficar em leituras idempotentes ou usar deduplicação. O diagrama marca “Retry com efeito colateral” como risco.

3. *Pergunta (número ou limite):* Quantas `model_calls` e quantos registros de passo o exemplo registrou para o pedido 6120?

   *Resposta:* Uma `model_calls` e três passos no log (`consultar_pedido` falhou na tentativa 1, ok na 2, depois `redigir_resposta` ok), com `retries` contado como 2 no JSON impresso em 2026-12-14 (valores sujeitos a mudança).

## Referências

1. Anthropic. *Building effective agents — workflows*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
2. Anthropic. *When to use agents — predictability*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
3. Anthropic. *Workflow Routing*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
4. Anthropic. *Simplest solution*. https://www.anthropic.com/research/building-effective-agents (acesso em 2026-12-14).
5. Temporal Technologies. *Temporal Workflow — resilient*. https://docs.temporal.io/workflows (acesso em 2026-12-14).
6. Temporal Technologies. *Event History*. https://docs.temporal.io/workflows (acesso em 2026-12-14).
7. Temporal Technologies. *Activities*. https://docs.temporal.io/workflows (acesso em 2026-12-14).
8. Cloudflare. *Workflows — retries*. https://developers.cloudflare.com/workflows/ (acesso em 2026-12-14).
9. Cloudflare. *Workflows — approval pause*. https://developers.cloudflare.com/workflows/ (acesso em 2026-12-14).