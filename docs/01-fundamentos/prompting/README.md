---
status: verificado
etapas_criticas: [critério, prompt, modelo, resposta, teste, ajuste]
resumo_modulo: "O prompt como especificação da tarefa: papel, contexto, exemplos e formato da resposta. Explica por que pedido vago gera resposta vaga e por que cada ajuste precisa ser medido, não sentido."
revisar_em: 2027-06-10
---

# Prompting

## Definição

O **prompt** é o texto que você entrega ao modelo de linguagem para dizer o que ele deve fazer, e na prática funciona como a especificação da tarefa: pode trazer uma instrução em linguagem natural, o contexto necessário, exemplos do que se espera e o formato da resposta. No caso mais simples há só a instrução: o paper que apresentou o GPT-3 chama de **zero-shot** a situação em que o modelo não recebe demonstração nenhuma, só uma instrução em linguagem natural. [[1]](https://arxiv.org/html/2005.14165) O **prompting** é a prática de escrever e ajustar esse texto até o modelo fazer a tarefa de forma confiável, sem retreinar o modelo.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), já sabe quanto os tickets custam em [tokens](../tokens/README.md) e como a [temperatura](../temperatura-e-top-p/README.md) mexe no sorteio. Agora ela quer que o modelo mande cada ticket para uma de quatro filas: `cancelamento`, `reembolso`, `cobranca` ou `entrega`. O primeiro prompt é o que qualquer pessoa escreveria:

```text
Classifique este ticket de suporte.

Ticket: Quero cancelar a assinatura e receber o reembolso do último mês.
```

Em vez de olhar duas ou três respostas e achar bom ou ruim, Marina monta um **conjunto de teste**: 40 tickets escritos à mão, 10 por fila, cada um com a fila certa já marcada, alguns ambíguos de propósito (como o do exemplo, que pede cancelamento *e* dinheiro de volta). Ela roda cada versão do prompt nos 40 tickets e mede duas coisas: se o modelo respondeu só com o nome da fila, e se a fila estava certa. O experimento foi executado em 2026-12-12 com o modelo local `Qwen2.5-1.5B-Instruct` (Python 3.12.3, `torch` 2.15.0 e `transformers` 5.27.1, na CPU), sem sorteio, para que a diferença venha só do prompt. É um modelo pequeno, então vale como ilustração do método, não como medida de modelos grandes. Os tokens abaixo são só os da instrução, contados com o tokenizador do próprio modelo.

O segundo prompt, o v2, é uma especificação. Ele vai no **prompt de sistema** (as instruções fixas da conversa, enviadas separadas da mensagem do usuário, que aqui só traz `Ticket: ...`):

```text
Você classifica tickets do suporte de uma loja virtual que vende produtos físicos e planos por assinatura.
Cada ticket vai para uma fila, então escolha exatamente uma categoria:
- cancelamento: o cliente quer encerrar uma assinatura ou plano, para deixar de pagar daqui para frente.
- reembolso: o cliente quer o dinheiro de volta por algo que já pagou.
- cobranca: o cliente contesta um valor cobrado (cobrança duplicada, valor errado, taxa que não reconhece).
- entrega: o assunto é um pedido físico (atraso, rastreio, endereço, item faltando).
Regras de desempate: se o cliente pede para cancelar e também quer o dinheiro de volta, use reembolso. Cancelar um pedido físico atrasado é entrega, não cancelamento.
Responda somente com uma destas palavras: cancelamento, reembolso, cobranca, entrega.
```

O v3 acrescenta ao v2 cinco exemplos de ticket com a fila certa, e o v3b mostra os mesmos exemplos de outro jeito (os detalhes vêm adiante). Os números ficaram assim:

| Versão | Instrução (tokens) | Respondeu só o rótulo | Fila certa |
| --- | --- | --- | --- |
| v1, pedido vago | 8 | 0 de 40 | 19 de 40 |
| v2, especificação | 219 | 39 de 40 | 37 de 40 |
| v3, exemplos escritos como texto | 341 | 12 de 40 | 36 de 40 |
| v3b, exemplos como turnos de conversa | 328 | 40 de 40 | 36 de 40 |

A coluna "Fila certa" olha qual nome de fila aparece primeiro na resposta, mesmo que venha no meio de uma frase. O v1 nem diz quais são as filas e respondeu sempre em prosa ("Este ticket de suporte parece ser sobre..."), então seus 19 acertos são os casos em que a prosa citou a palavra certa por acaso. Marina fica com três perguntas: o que o v2 tem que o v1 não tinha, por que os exemplos do v3 não ajudaram (e ainda estragaram o formato) e por que os mesmos tickets continuam errando.

## Como Funciona na Prática

O v1 falhou porque o modelo não tinha como adivinhar a tarefa. A documentação da Anthropic sugere pensar no modelo como um funcionário novo e brilhante, mas que não conhece as normas e os fluxos da sua empresa: quanto mais precisa a explicação, melhor o resultado. [[2]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) O v2 é essa explicação. Ele diz quem o modelo é (um classificador de tickets de uma loja, o **papel**, que, segundo a documentação, ao ser definido no prompt de sistema orienta o comportamento e o tom do modelo [[4]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)), diz para que serve a resposta ("cada ticket vai para uma fila"), define cada fila com um critério e resolve os conflitos com regras de desempate. Explicar o *porquê* da instrução também ajuda, porque dá ao modelo mais informação sobre o seu objetivo. [[3]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) A última linha define o formato, e está escrita pelo lado positivo ("responda somente com uma destas palavras") porque a orientação é dizer o que fazer, não o que não fazer. [[5]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) O efeito nos números foi grande: de 0 para 39 respostas só com o rótulo e de 19 para 37 filas certas. A única resposta fora do formato foi `cancelamento, reembolso`, com duas filas em vez de uma.

O v2 ainda errou três tickets: dois que pedem cancelamento *e* dinheiro de volta (o prompt manda usar `reembolso` e o modelo respondeu `cancelamento`) e um que pede o valor do frete de volta (respondeu `cobranca`). Escrever a regra no prompt não garante que o modelo a siga, e é por isso que os tickets ambíguos entraram no conjunto de teste.

A segunda ferramenta são os exemplos. Mostrar ao modelo algumas demonstrações da tarefa, dentro do próprio prompt e sem alterar seus pesos, é o que o paper do GPT-3 chama de **few-shot** (poucos exemplos). [[6]](https://arxiv.org/html/2005.14165) O mesmo trabalho usa o termo **aprendizado em contexto** (*in-context learning*) para essa capacidade de se adaptar à tarefa só com o que está no prompt. [[7]](https://arxiv.org/html/2005.14165) A documentação da Anthropic afirma que exemplos estão entre as formas mais confiáveis de orientar formato, tom e estrutura, [[8]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) que devem espelhar o caso de uso real [[9]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) e recomenda de 3 a 5 exemplos (número da documentação atual, sujeito a mudança). [[10]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) O paper observa que o desempenho melhora com a descrição da tarefa e com o número de exemplos, [[11]](https://arxiv.org/html/2005.14165) e também que, sem exemplos, às vezes é difícil comunicar o conteúdo ou o formato da tarefa. [[13]](https://arxiv.org/html/2005.14165) Marina então acrescentou cinco exemplos ao v2, incluindo um ticket que pede cancelamento e dinheiro de volta.

Só que o v3 trouxe uma surpresa. As filas certas caíram de 37 para 36, uma diferença de um ticket em 40 que não prova nada, e o formato piorou muito: só 12 respostas vieram limpas. Marina tinha escrito os exemplos como `Ticket: ...` e `Categoria: reembolso`, e o modelo passou a responder no formato `categoria: cobranca`, copiando o formato do exemplo em vez de obedecer à última linha do prompt. Faz sentido com a própria documentação: o exemplo é uma das formas mais fortes de moldar o formato. [[8]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) No v3b ela mudou só uma coisa: os mesmos exemplos viraram turnos de conversa, cada um com a mensagem do usuário (`Ticket: ...`) e a resposta do modelo (só o nome da fila). O formato foi para 40 de 40, mas as filas certas ficaram em 36: os dois tickets de cancelamento com reembolso e o do frete continuaram errados, e um pedido atrasado que o v2 acertava passou a errar. Os exemplos pagaram o formato, não a precisão. O ganho de exemplos cresce com o tamanho do modelo no paper, [[12]](https://arxiv.org/html/2005.14165) e um modelo de cerca de 1,5 bilhão de parâmetros (o "1.5B" do nome) é pequeno perto do GPT-3, que tem 175 bilhões, [[23]](https://arxiv.org/html/2005.14165) então esse resultado não vale como regra para modelos maiores.

Nada disso teria aparecido sem medir. A documentação da Anthropic parte de três pontos antes de qualquer ajuste: critérios de sucesso definidos, algum jeito de testá-los na prática e uma primeira versão do prompt, [[14]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview) e que os critérios devem ser mensuráveis. [[15]](https://platform.claude.com/docs/en/test-and-evaluate/define-success) A meta de Marina (ilustrativa) é pelo menos 90% das filas certas, ou seja, 36 de 40, e 100% das respostas no formato. Por essa régua, só o v3b passa nos dois critérios; o v2 acerta a fila (37), mas quebra o formato uma vez. O teste também precisa espelhar a tarefa real, [[16]](https://platform.claude.com/docs/en/test-and-evaluate/define-success) com casos ambíguos, daqueles em que até pessoas discordariam, [[17]](https://platform.claude.com/docs/en/test-and-evaluate/define-success) e, para respostas categóricas como as filas de Marina, comparar a resposta com a marcada à mão é adequado. [[18]](https://platform.claude.com/docs/en/test-and-evaluate/define-success) O ciclo é: mudar uma coisa por vez, rodar o mesmo conjunto, comparar e olhar os erros. Os erros do v3b dizem onde agir a seguir: reescrever a regra de desempate, ou aceitar que um modelo desse tamanho não a segue.

## Diagrama

![O ciclo do prompting: o critério de sucesso define o alvo, o prompt instrui o modelo, a resposta é conferida no conjunto de teste e o resultado leva a um ajuste de uma coisa por vez no prompt](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue o ciclo que Marina percorreu, da esquerda para a direita e de volta ao prompt:

- *Critério de sucesso:* o alvo medido antes de escrever qualquer coisa (no exemplo, pelo menos 36 de 40 filas certas e 100% das respostas no formato).
- *Prompt:* a especificação com papel, contexto, filas definidas, regras de desempate, formato e, às vezes, exemplos (caixa vermelha acima: cada palavra dele é paga em tokens a cada chamada).
- *Modelo:* lê o prompt e o ticket e gera a resposta.
- *Resposta:* o rótulo devolvido; é aqui que o formato pode quebrar e os casos ambíguos aparecem (caixa vermelha).
- *Conjunto de teste:* os 40 tickets com a fila certa marcada à mão, contra os quais cada resposta é conferida.
- *Ajuste:* a decisão de mudar uma coisa só, olhando os erros, e voltar ao prompt para rodar o mesmo conjunto de novo.

## Trade-offs e Armadilhas Comuns

Quatro cuidados valem anotação para o classificador de Marina.

- Ajustar por sensação. No v3, olhar três ou quatro respostas bonitas esconderia a queda de formato (12 de 40). E com 40 tickets, cada ticket vale 2,5 pontos percentuais: a diferença entre 37 e 36 é ruído, não evidência. Para decidir entre dois prompts parecidos, o conjunto de teste precisa ser maior e incluir os casos difíceis.
- Exemplos e instruções custam tokens em toda chamada. De 219 para 328 tokens de instrução, um lote de 1 milhão de tickets envia 328 milhões de tokens só de instrução, contra 219 milhões do v2 (conta linear, só para a ordem de grandeza, sem contar o ticket nem a resposta). No paper, a janela de contexto limita quantos exemplos cabem no prompt, [[20]](https://arxiv.org/html/2005.14165) e o espaço que eles ocupam deixa de estar disponível para o resto. Se o ganho for só de formato, pode ser mais barato tratar a resposta no código do que pagar por exemplos.
- Prompt não resolve tudo. A documentação da Anthropic lembra que às vezes é mais fácil melhorar latência e custo trocando de modelo do que ajustando o prompt. [[19]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview) Se o modelo pequeno insiste em errar a regra de desempate, o próximo teste pode ser um modelo maior, medido no mesmo conjunto.
- Um prompt vale para um modelo. A documentação avisa que técnicas medidas em um modelo devem ser testadas nas suas próprias avaliações antes de serem aplicadas a outro. [[21]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) Há também mudanças que quebram o prompt de vez: o **prefill** (começar a resposta do modelo por você, dando um trecho inicial para ele continuar) deixou de ser aceito a partir do Claude 4.6, e as requisições com prefill retornam erro 400. [[22]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) Esses detalhes são específicos desse fornecedor e podem mudar, então rode o conjunto de teste a cada troca de modelo.

## Termos Novos

- **Prompt** — texto entregue ao modelo para dizer o que fazer; funciona como a especificação da tarefa (instrução, contexto, exemplos e formato da resposta).
- **Prompting** — prática de escrever e ajustar o prompt até o modelo fazer a tarefa de forma confiável, sem retreinar o modelo.
- **Zero-shot** — uso do modelo só com uma instrução em linguagem natural, sem nenhum exemplo da tarefa.
- **Few-shot** — uso do modelo com alguns exemplos da tarefa dentro do próprio prompt, sem alterar seus pesos.
- **Aprendizado em contexto** — capacidade do modelo de se adaptar a uma tarefa só com o que está no prompt (instruções e exemplos), sem atualizar seus pesos.
- **Prompt de sistema** — instruções fixas da conversa (papel, regras, formato), enviadas separadas da mensagem do usuário.
- **Papel** — frase do prompt que diz quem o modelo deve ser na tarefa, para orientar seu comportamento e tom.
- **Conjunto de teste** — lista de entradas reais ou realistas, cada uma com a resposta certa marcada à mão, usada para medir se um prompt funciona.
- **Prefill** — técnica de começar a resposta do modelo por você, dando um trecho inicial para ele continuar.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina comparou o v2 (219 tokens de instrução, 39 de 40 respostas só com o rótulo, 37 de 40 filas certas) e o v3b (cerca de 328 tokens, 40 de 40 só com o rótulo, 36 de 40 filas certas). A meta dela é pelo menos 90% de filas certas e 100% das respostas no formato. Qual versão ela deve usar, o que cada uma ganha e perde, e o que mais ela pode tentar antes de pagar pelos exemplos?

   *Resposta:* Pela meta, o v3b: é a única versão que passa nos dois critérios (36 de 40 filas é exatamente 90%, e o formato fecha em 40 de 40). O v2 é mais barato (219 tokens contra cerca de 328) e acerta uma fila a mais (37 contra 36, diferença de um ticket que é ruído), mas quebra o formato uma vez, quando respondeu `cancelamento, reembolso`. O v3b troca esse ganho de formato por mais de 100 tokens pagos em toda chamada. Antes de pagar pelos exemplos, ela pode tratar a resposta no código, se o ganho for só de formato, reescrever a regra de desempate que os dois prompts continuam errando ou testar um modelo maior no mesmo conjunto de teste, já que às vezes é mais fácil melhorar o resultado trocando de modelo do que ajustando o prompt. [[19]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview)

2. *Pergunta (falha ou armadilha):* Um colega de Marina escreveu os exemplos do v3 como `Ticket: ...` seguido de `Categoria: reembolso`, testou três tickets à mão, achou as respostas ótimas e aprovou o prompt. Em produção, o código que lê só o nome da fila quebrou em boa parte das respostas. O que aconteceu, por quê, como o problema teria aparecido antes e como corrigir?

   *Resposta:* O modelo copiou o formato dos exemplos e passou a responder `categoria: cobranca` em vez de só o nome da fila, ignorando a última linha do prompt; no experimento, só 12 de 40 respostas vieram limpas. Isso é coerente com a documentação da Anthropic, para quem os exemplos estão entre as formas mais confiáveis de orientar o formato. [[8]](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) Três tickets lidos à mão não mostram isso, e a métrica de filas certas sozinha também não (o v3 teve 36 de 40, quase igual ao v2, porque o nome da fila aparece dentro da frase); só o conjunto de teste, medindo o formato à parte, denuncia o problema. A correção é manter os mesmos exemplos como turnos de conversa, cada um com a mensagem do usuário e a resposta só com o nome da fila (o v3b, 40 de 40 no formato), ao custo de cerca de 328 tokens de instrução contra 219. A alternativa é tratar a resposta no código. O resultado vem de um modelo pequeno e não vale como regra para modelos maiores. [[12]](https://arxiv.org/html/2005.14165)

3. *Pergunta (número, limite ou caso novo):* Marina escreve um v4 que acerta 38 de 40 filas, contra 37 do v2. Ela deve trocar por causa disso? E, num lote de 1 milhão de tickets, quantos tokens de instrução a mais o v3b envia em relação ao v2, e o que essa conta não inclui?

   *Resposta:* Não, só por isso. Com 40 tickets, cada ticket vale 2,5 pontos percentuais, então uma diferença de um ticket é ruído, não evidência. Para decidir entre prompts parecidos, o conjunto de teste precisa ser maior e incluir os casos difíceis, e o formato também precisa ser conferido, não só a fila. No lote de 1 milhão de tickets, o v3b envia 328 milhões de tokens de instrução contra 219 milhões do v2, ou seja, 109 milhões a mais. A conta é linear e só dá a ordem de grandeza: não inclui o ticket nem a resposta do modelo, e o doc não converte tokens em dinheiro, que depende do preço do modelo (veja o card de [tokens](../tokens/README.md)).

## Referências

1. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 1 (definição das três condições de avaliação). https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
2. Anthropic. *Prompting best practices*, seção General principles, subseção Be clear and direct. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
3. Anthropic. *Prompting best practices*, seção General principles, subseção Add context to improve performance. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
4. Anthropic. *Prompting best practices*, seção General principles, subseção Give Claude a role. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
5. Anthropic. *Prompting best practices*, seção Output and formatting, subseção Control the format of responses. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
6. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 2 (Approach), definição de Few-Shot. https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
7. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 1 (definição das três condições de avaliação). https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
8. Anthropic. *Prompting best practices*, seção General principles, subseção Use examples effectively. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
9. Anthropic. *Prompting best practices*, subseção Use examples effectively (lista Relevant). https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
10. Anthropic. *Prompting best practices*, subseção Use examples effectively. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
11. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 1, parágrafo sobre a Figura 1.2. https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
12. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 1, parágrafo sobre a Figura 1.2. https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
13. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 2 (Approach), definição de One-Shot. https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
14. Anthropic. *Prompt engineering overview*, seção Before prompt engineering. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview (acesso em 2026-12-12).
15. Anthropic. *Define success criteria and build evaluations*, seção Define your success criteria. https://platform.claude.com/docs/en/test-and-evaluate/define-success (acesso em 2026-12-12).
16. Anthropic. *Define success criteria and build evaluations*, seção Build evaluations (Be task-specific). https://platform.claude.com/docs/en/test-and-evaluate/define-success (acesso em 2026-12-12).
17. Anthropic. *Define success criteria and build evaluations*, seção Build evaluations (Example edge cases). https://platform.claude.com/docs/en/test-and-evaluate/define-success (acesso em 2026-12-12).
18. Anthropic. *Define success criteria and build evaluations*, seção Build evaluations (exact match evaluation). https://platform.claude.com/docs/en/test-and-evaluate/define-success (acesso em 2026-12-12).
19. Anthropic. *Prompt engineering overview*, seção When to prompt engineer. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview (acesso em 2026-12-12).
20. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 2 (Approach), definição de Few-Shot. https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
21. Anthropic. *Prompting best practices*, seção General principles (parágrafo de abertura). https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
22. Anthropic. *Prompting best practices*, seção Output and formatting, subseção Migrating away from prefilled responses. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (acesso em 2026-12-12).
23. Brown, T. B. et al. *Language Models are Few-Shot Learners*, seção 1 (Introduction), parágrafo que apresenta o GPT-3. https://arxiv.org/html/2005.14165 (acesso em 2026-12-12).
