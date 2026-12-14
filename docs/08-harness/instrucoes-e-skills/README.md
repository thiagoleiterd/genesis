---
status: verificado
etapas_criticas:
  [instruções sempre ligadas, metadados de skills, modelo escolhe skill, corpo da skill entra, tarefa executada, contexto enxuto]
resumo_modulo: 'Instruções persistentes (AGENTS.md, rules) ficam sempre no contexto; skills são procedimentos sob demanda — curadoria evita inflar tokens.'
revisar_em: 2027-06-14
---

# Instruções e skills

## Definição

O par instruções–skills descreve como o [harness](../anatomia-do-harness/README.md) separa o que o modelo vê *sempre* do que entra só quando a tarefa pede. **Instruções** são texto persistente no contexto — prompt de sistema, `AGENTS.md` ou regras versionadas no repositório — que fixam papel, limites e convenções. [[5]](https://cursor.com/docs/context/rules) [[7]](https://agents.md/) **Skills** são pacotes de procedimento (por exemplo `SKILL.md`) descobertos no disco e cujo corpo completo só é carregado quando o modelo (ou o usuário) invoca aquela skill. [[3]](https://code.claude.com/docs/en/agent-sdk/skills) Isso aplica o mesmo princípio do [context engineering](../../05-custo-e-latencia/context-engineering/README.md): curar, a cada turno, o conjunto mínimo de tokens de alta qualidade no contexto. [[1]](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) [[2]](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

## Exemplo Real

Camila refatorou o assistente de Pedro (cenário ilustrativo) com três skills de suporte e um bloco curto de instruções sempre ligadas. Antes, ela colava o texto inteiro das três skills em todo turno; depois, deixou só metadados (nome + descrição) no catálogo e carrega o corpo de `refund-policy` quando a mensagem pede reembolso. O script `.cache/examples/instrucoes-e-skills.py` estimou tokens em 2026-12-14 com `make example F=.cache/examples/instrucoes-e-skills.py` (Python 3.11.15, biblioteca padrão, 256 MB, 1 CPU, 60 s, sem rede):

```json
{"comparison": {"naive_all_skills": {"mode": "naive_all_skills", "always_on_tokens": 21, "skills_tokens": 1150, "total_estimated_tokens": 1171, "skills_loaded": ["refund-policy", "escalate-ticket", "tracking-delay"]}, "on_demand": {"mode": "on_demand", "always_on_tokens": 21, "skill_metadata_tokens": 33, "skill_body_tokens": 420, "total_estimated_tokens": 474, "skills_loaded": ["refund-policy"]}}, "tokens_saved": 697}
```

Colar tudo custava 1171 tokens estimados contra 474 no modo sob demanda (`tokens_saved`: 697). Camila pergunta: o que pode ficar nas instruções fixas sem repetir o que já está nas skills, e como o harness impede que skills não listadas vazem para o modelo?

## Como Funciona na Prática

Camila começa pelas instruções sempre ligadas: poucas frases que valem em qualquer ticket — idioma, ordem de consulta a tools, proibição de ações destrutivas sem confirmação. A Anthropic recomenda o menor conjunto que ainda define o comportamento esperado; instruções longas demais competem com histórico e tools na mesma janela. [[9]](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) No ecossistema de código, `AGENTS.md` concentra build, testes e estilo num lugar previsível para vários agentes. [[7]](https://agents.md/) Em editores como o Cursor, regras de projeto em `.cursor/rules` entram no início do contexto quando `alwaysApply` é verdadeiro ou quando o agente acha a descrição relevante — o mesmo princípio de contexto persistente. [[5]](https://cursor.com/docs/context/rules) [[6]](https://cursor.com/docs/context/rules)

Skills ocupam o segundo andar. No Agent SDK, cada skill vive em `SKILL.md`; o runtime descobre metadados na subida e injeta o conteúdo completo só na invocação — por decisão do modelo ou comando `/nome`. [[3]](https://code.claude.com/docs/en/agent-sdk/skills) [[4]](https://code.claude.com/docs/en/agent-sdk/skills) Camila expõe ao modelo apenas descrições curtas no catálogo (33 tokens estimados no script) e deixa 420 tokens do fluxo de reembolso para quando a skill dispara.

Quando a mensagem menciona “quero reembolso”, o modelo escolhe `refund-policy`; o harness anexa o corpo da skill e a tarefa segue com o procedimento detalhado sem carregar `escalate-ticket` ou `tracking-delay`. Se ela restringir a lista `skills` no SDK, entradas não listadas deixam de ser visíveis ao modelo mesmo que os arquivos existam no disco. [[10]](https://code.claude.com/docs/en/agent-sdk/skills)

Em monorepos, instruções podem aninhar: o `AGENTS.md` mais próximo do arquivo editado prevalece sobre o da raiz — útil para times diferentes no mesmo repositório. [[8]](https://agents.md/) Skills não substituem instruções: instruções definem o chão comum; skills são playbooks opcionais. Misturar os dois no mesmo bloco gigante recria o modo `naive_all_skills` que o experimento penalizou.

O exemplo usa contagem por palavras, catálogo fictício e nenhuma API. Em produção, Camila mediria tokens reais, revisaria descrições de skills como contrato de roteamento e manteria regras focadas (a documentação do Cursor sugere evitar colar guias inteiros). [[5]](https://cursor.com/docs/context/rules)

## Diagrama

![Instruções e skills: bloco fixo, catálogo, escolha e corpo sob demanda; risco de colar tudo sempre](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Instruções sempre ligadas:* papel e limites presentes em todo turno.
- *Metadados de skills:* nomes e descrições curtas no catálogo.
- *Modelo escolhe skill:* roteamento conforme o pedido do usuário.
- *Corpo da skill entra:* procedimento completo só quando necessário.
- *Tarefa executada:* fluxo detalhado guia tools e respostas.
- *Contexto enxuto:* janela preservada para histórico e tools.

## Trade-offs e Armadilhas Comuns

- Inliner todas as skills em instruções fixas repete o erro de 1171 tokens no mock; prefira metadados + carga sob demanda. [[1]](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Skill sem `description` clara vira ruído ou nunca é escolhida — trate descrição como interface de roteamento. [[4]](https://code.claude.com/docs/en/agent-sdk/skills)
- Regra `alwaysApply` para tudo esmaga a janela; use anexação inteligente ou globs por pasta. [[6]](https://cursor.com/docs/context/rules)
- Duplicar o mesmo procedimento em `AGENTS.md` e em skill gera divergência; uma fonte canônica por fluxo.
- Listar skill no disco mas omitir da opção `skills` do SDK confunde operadores — documente o allowlist. [[10]](https://code.claude.com/docs/en/agent-sdk/skills)
- Números do script são estimados em 2026-12-14 e mudam com texto real e tokenizer.

## Termos Novos

- **Instruções** — texto persistente no contexto do agente (sistema, `AGENTS.md` ou regras) que define papel e limites em todo turno.
- **Skills** — procedimentos empacotados (por exemplo `SKILL.md`) carregados sob demanda quando relevantes ou invocados pelo nome.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Camila hesita entre colar o texto das três skills no system prompt ou usar catálogo + carga sob demanda. O que o experimento recomenda?

   *Resposta:* O modo `naive_all_skills` estimou 1171 tokens contra 474 no `on_demand` para um caso de reembolso (`tokens_saved` 697). Manter metadados no catálogo e carregar só o corpo da skill escolhida preserva janela, alinhado ao conjunto mínimo de tokens de alta qualidade. [[1]](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

2. *Pergunta (falha ou armadilha):* Uma skill existe no disco mas Camila a omitiu da lista `skills` do SDK. O que o modelo enxerga?

   *Resposta:* O modelo não vê skills fora da lista allowlist, embora os arquivos continuem no filesystem e possam ser lidos por outras tools. [[10]](https://code.claude.com/docs/en/agent-sdk/skills) Operadores devem documentar o allowlist para não achar que tudo descoberto está ativo.

3. *Pergunta (número ou caso novo):* Quantos tokens estimados de corpo skill entraram no modo `on_demand` quando só `refund-policy` foi carregada?

   *Resposta:* `skill_body_tokens` é 420, somados a 21 de instruções sempre ligadas e 33 de metadados do catálogo, total 474 tokens estimados no JSON do script.

## Referências

1. Anthropic. *Effective context engineering — high-signal tokens*. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
2. Anthropic. *Effective context engineering — curating tokens*. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
3. Anthropic. *Agent SDK skills — load on invoke*. https://code.claude.com/docs/en/agent-sdk/skills (acesso em 2026-12-14).
4. Anthropic. *Agent SDK skills — model-invoked*. https://code.claude.com/docs/en/agent-sdk/skills (acesso em 2026-12-14).
5. Cursor. *Rules — persistent context*. https://cursor.com/docs/context/rules (acesso em 2026-12-14).
6. Cursor. *Rules — Apply Intelligently*. https://cursor.com/docs/context/rules (acesso em 2026-12-14).
7. Agentic AI Foundation. *AGENTS.md — predictable place*. https://agents.md/ (acesso em 2026-12-14).
8. Agentic AI Foundation. *AGENTS.md — closest file wins*. https://agents.md/ (acesso em 2026-12-14).
9. Anthropic. *Effective context engineering — minimal system prompt*. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (acesso em 2026-12-14).
10. Anthropic. *Agent SDK skills — allowlist*. https://code.claude.com/docs/en/agent-sdk/skills (acesso em 2026-12-14).