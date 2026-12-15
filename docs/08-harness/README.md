# 08 · Harness

Tudo que cerca o modelo num agente e decide se ele funciona de verdade: o loop e as ferramentas, as instruções do projeto, a memória entre sessões, o ambiente isolado de execução e a verificação automática do que o agente fez.

![Mapa do módulo Harness](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
| Conceito | Release | Estado | Resumo |
| --- | --- | --- | --- |
| [Anatomia do harness](anatomia-do-harness/README.md) | R2 | verificado | O harness é o runtime ao redor do modelo: contexto (instruções, tools, histórico), laço de inferência e execução, limites e camadas que os outros cards do módulo detalham. |
| [Instruções e skills](instrucoes-e-skills/README.md) | R2 | verificado | Instruções persistentes (AGENTS.md, rules) ficam sempre no contexto; skills são procedimentos sob demanda — curadoria evita inflar tokens. |
| [Memória e estado](memoria-e-estado/README.md) | R3 | verificado | Memória do harness fica fora do modelo (KV, sessões, arquivo): histórico entre turnos, compactação da janela e TTL por sessão. |
| [Sandbox e ambiente](sandbox-e-ambiente/README.md) | R3 | verificado | Sandbox isola execução de tools (allowlist, container ou workspace) para limitar dano quando o modelo erra ou é abusado. |
| [Verificação e hooks](verificacao-e-hooks/README.md) | R3 | verificado | Hooks no host verificam ou bloqueiam tools e edições; saídas boas ou ruins alimentam golden set e CI. |
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

A anatomia do harness nomeia o laço e as camadas ao redor do modelo.

Instruções e skills curam o contexto (sempre ligado versus sob demanda).

Memória e estado persistem fatos e histórico fora do modelo, com resumo e TTL.

Sandbox e ambiente isolam a execução das tools.

Verificação e hooks fecham o ciclo com checagens determinísticas no host e evals no CI, alinhados ao golden set.
