---
status: verificado
etapas_criticas: [ticket, schema, decodificação restrita, json válido, validar no código]
resumo_modulo: "Como fazer o modelo devolver JSON que o código consegue ler, sem depender de pedir com jeito: o schema descreve a forma e a decodificação restrita impede respostas fora dela. Garante a forma, não a verdade, e ainda exige validar, tratar recusas e respostas cortadas."
revisar_em: 2027-06-10
---

# Structured output

## Definição

**Structured output** (saída estruturada) é um recurso de API que restringe a resposta do modelo a seguir um **schema**, a descrição formal da estrutura esperada (campos, tipos e valores permitidos), de modo que o resultado seja válido e analisável pelo código que vem depois. [[1]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) O formato costuma ser o **JSON**, um formato de texto muito usado para aplicações trocarem dados, [[2]](https://platform.openai.com/docs/guides/structured-outputs) e um padrão para escrever o schema é o **JSON Schema**, um vocabulário para descrever dados em JSON e validá-los com consistência. [[3]](https://json-schema.org/) Na prática, o modelo deixa de ser só uma fonte de texto e passa a se comportar como uma função: entra um ticket, sai um objeto com os campos combinados.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), já classifica os tickets de suporte com um [prompt](../prompting/README.md) que pede uma única palavra, a fila. Agora o sistema de filas precisa de mais do que isso: um objeto com a `fila` (uma entre `cancelamento`, `reembolso`, `cobranca` e `entrega`) e um campo `urgente`, verdadeiro ou falso, e o código dela faz `json.loads` na resposta. Ela escreve o schema abaixo e uma checagem que tenta ler cada resposta como JSON e depois valida o objeto contra o schema (Python 3.12.3 com `jsonschema` 4.26.0, em 2026-12-12):

```python
schema = {
    'type': 'object',
    'properties': {
        'fila': {'enum': ['cancelamento', 'reembolso', 'cobranca', 'entrega']},
        'urgente': {'type': 'boolean'},
    },
    'required': ['fila', 'urgente'],
    'additionalProperties': False,
}
```

O **enum** é uma lista fechada de valores permitidos, e `additionalProperties: false` proíbe campos além dos listados. Marina testa sete respostas para o ticket "quero cancelar a assinatura e receber o reembolso do último mês". As respostas foram escritas à mão, para ilustrar os tipos de falha, e não saíram de um modelo real:

| Resposta | Vira JSON? | Segue o schema? |
| --- | --- | --- |
| A. `{"fila": "reembolso", "urgente": false}` | Sim | Sim |
| B. `Claro! Aqui está a classificação: {"fila": ...}` | Não | não se aplica |
| C. o mesmo objeto dentro de um bloco de código com crases | Não | não se aplica |
| D. `{"fila": "reembolso"}` | Sim | Não: falta `urgente` |
| E. `{"fila": "devolucao", "urgente": false}` | Sim | Não: `devolucao` não está no enum |
| F. `{"fila": "reembolso", "urgente": "nao"}` | Sim | Não: `"nao"` não é booleano |
| G. `{"fila": "cancelamento", "urgente": false}` | Sim | Sim |

Cinco dos sete casos (B a F) quebram o código de Marina de formas diferentes: duas respostas não viram JSON, uma não traz um campo obrigatório, uma traz um valor fora da lista e uma traz o tipo errado. Das duas que passam na validação, a A é a esperada e a G não é. Ela fica com duas perguntas: como impedir que o modelo produza as respostas B a F, em vez de tentar de novo a cada falha, e o que a G ensina sobre o que o schema garante.

## Como Funciona na Prática

Pedir JSON no prompt não é garantia, porque o modelo gera texto token a token e a forma é só mais uma coisa que ele tenta acertar. A documentação da Anthropic lista o que acontece sem o recurso: o modelo pode gerar JSON malformado ou entradas de ferramenta inválidas que quebram a aplicação. [[4]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) São as respostas B a F de Marina, e cada uma exigiria tratamento de erro e nova tentativa.

A saída é mudar *como* o texto é gerado. Os structured outputs da Anthropic garantem respostas conformes ao schema por meio de **decodificação restrita** (*constrained decoding*), [[5]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) (a garantia vale "na maioria dos casos", como as Armadilhas detalham). Em termos simples, e esta é a explicação do doc, não um detalhe da fonte, o servidor compila o schema numa gramática e só deixa o modelo sortear, a cada passo, tokens que mantêm a resposta dentro dela. Do lado de quem usa, o pedido leva o schema no parâmetro `output_config.format`, com o tipo `json_schema`. [[6]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) A documentação não detalha o algoritmo, então a simulação abaixo é uma ilustração simplificada do princípio, com pontuações inventadas para o exemplo. Ela usa o mesmo sorteio do card de [temperatura e top-p](../temperatura-e-top-p/README.md): numpy 2.4.6, probabilidades por softmax e, com a restrição, os tokens não permitidos zerados e o restante renormalizado para somar 1.

| Passo | Token | Sem restrição | Com restrição |
| --- | --- | --- | --- |
| 1º token da resposta | `{` | 0,736 | 1,000 |
| | `Claro` | 0,122 | 0 |
| | ` ``` ` (bloco de código) | 0,082 | 0 |
| | `Categoria` | 0,060 | 0 |
| Valor de `fila` | `cancelamento` | 0,384 | 0,494 |
| | `reembolso` | 0,284 | 0,366 |
| | `cobranca` | 0,078 | 0,100 |
| | `entrega` | 0,032 | 0,041 |
| | `devolucao` | 0,095 | 0 |
| | `Reembolso` | 0,128 | 0 |

No primeiro token, 26,4% da probabilidade estava em começos que não são JSON (as respostas B e C); com a restrição só sobra a chave de abertura. No valor da fila, 22,3% estava em palavras fora do enum, como `devolucao` (a resposta E) e `Reembolso` com letra maiúscula, e esse peso é redistribuído entre os valores permitidos. As respostas D e F são o mesmo princípio aplicado a campos obrigatórios e a tipos. O schema não afeta o que o modelo "pensa", só o que ele pode escrever. A simulação mostra o princípio e não uma garantia absoluta: na prática, a Anthropic avisa que a capitalização de valores de enum pode escapar (veja as Armadilhas).

A própria tabela mostra o limite. Mesmo com a restrição, `cancelamento` (0,494) continua à frente de `reembolso` (0,366), e esse é o caso G: um objeto perfeito, válido, com a fila errada para um ticket que pede cancelamento e dinheiro de volta (pelas regras de desempate do prompt de Marina, a certa seria `reembolso`). A forma passa a ser garantida; a verdade, não. A OpenAI diz o mesmo: o recurso restringe a saída ao schema, mas a aplicação ainda precisa tratar recusas, respostas incompletas e erros de API, e validar as regras de negócio que o schema não expressa. [[7]](https://platform.openai.com/docs/guides/structured-outputs)

Há também uma diferença de gerações. O **JSON mode**, oferecido antes pela OpenAI, garante apenas JSON válido, enquanto o Structured Outputs garante a aderência ao schema; [[8]](https://platform.openai.com/docs/guides/structured-outputs) a empresa recomenda sempre preferir o segundo, quando possível. [[9]](https://platform.openai.com/docs/guides/structured-outputs) Se Marina vir "JSON mode" num tutorial, é o recurso mais fraco: ele teria resolvido as respostas B e C, mas não D, E nem F.

Nada disso é de graça. Na primeira vez que um schema é usado há latência extra enquanto a gramática compila, [[10]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e as gramáticas ficam em cache por 24 horas desde o último uso (a documentação da Anthropic na data de acesso). [[11]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) O modelo também recebe um prompt de sistema extra explicando o formato, o que aumenta a contagem de tokens de entrada, [[12]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e o schema precisa caber em um subconjunto do JSON Schema: schemas recursivos [[13]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e restrições numéricas como valor mínimo e máximo não são aceitos, [[14]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e cada parâmetro opcional dobra aproximadamente uma parte do espaço de estados da gramática, [[15]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) o que dá um motivo para tornar campos obrigatórios sempre que possível. Além disso, a documentação limita a 24 o total de parâmetros opcionais somados nos schemas de uma requisição, então um schema com muitos campos opcionais de comentário esbarra nesse teto. [[16]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) Esses são detalhes de um fornecedor na data de acesso, e a OpenAI tem a sua própria lista de schemas suportados.

## Diagrama

![Como o structured output funciona: o ticket entra no modelo, o schema restringe os tokens que podem ser sorteados na decodificação, sai um JSON válido que o código valida antes de entregar à fila; sem schema o texto livre quebra, a recusa ou o corte podem fugir do schema, e um JSON válido ainda pode estar errado](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue um ticket de Marina até a fila do sistema:

- *Ticket:* o texto do cliente, entregue ao modelo junto com o pedido de classificação.
- *Schema:* a descrição da forma da resposta (a fila entre quatro valores e o campo `urgente`), que restringe o que pode ser escrito.
- *Decodificação restrita:* a caixa amarela, onde o sorteio de cada token é limitado ao que mantém a resposta dentro do schema.
- *JSON válido:* a saída que sempre tem a forma combinada, e que o código consegue ler sem tentar de novo.
- *Validar no código:* a checagem do lado de Marina (com `jsonschema`), que repete o schema e confere as regras de negócio que ele não expressa.
- *Texto livre quebra:* o risco sem schema, as respostas B a F da tabela do exemplo.
- *Recusa ou corte:* a recusa por segurança e a resposta cortada pelo limite de tokens, que podem não seguir o schema.
- *Válido, mas errado:* o caso G, em que a forma está certa e a fila está errada.

## Trade-offs e Armadilhas Comuns

Cinco cuidados valem anotação para o roteador de tickets de Marina.

- Forma não é verdade. A resposta G passou no schema e ainda assim errou a fila. O schema pega quebra de formato, não erro de julgamento, e a qualidade da classificação continua dependendo do prompt e de um conjunto de teste. Para as regras que o schema não expressa (por exemplo, "urgente só vale para ticket de entrega"), a validação continua no código. [[7]](https://platform.openai.com/docs/guides/structured-outputs)
- A saída pode não seguir o schema em casos específicos. Uma **recusa** (quando o modelo se recusa a atender por segurança) pode não seguir o schema, porque a mensagem de recusa tem precedência sobre ele, [[17]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e uma resposta cortada por atingir o limite de tokens pode ficar incompleta e inválida. [[18]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) Marina deve conferir o motivo de parada da resposta antes de ler o JSON e tratar cada caso, em vez de supor que sempre chega um objeto completo.
- Letras maiúsculas e minúsculas em enums. A Anthropic avisa que a capitalização de valores de `enum` não é garantida e recomenda comparar sem diferenciar maiúsculas, evitando valores que só diferem nisso. [[19]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) No exemplo de Marina, `Reembolso` e `reembolso` seriam o mesmo valor para o roteador.
- Validar no código mesmo assim. A checagem com `jsonschema` das respostas A a G custa pouco, e o JSON Schema serve justamente para definir restrições que previnem erros e dados inválidos. [[20]](https://json-schema.org/) Ela cobre o que o fornecedor não aceita no schema enviado (como o mínimo e o máximo de um número) e serve de rede de segurança se o recurso não estiver disponível no modelo escolhido.
- Algumas combinações não funcionam. Na Anthropic, citações conflitam com as restrições estritas do schema, [[21]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) o que importa para quem quer ancorar respostas em trechos (assunto do card de [alucinação](../alucinacao/README.md)), e o prefill, técnica vista no card de prompting, é incompatível com a saída em JSON. [[22]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)

Quando não usar: se a saída é só uma palavra ou um texto livre para uma pessoa ler, o schema é custo sem ganho. E, segundo a OpenAI, a escolha entre chamada de função e formato de resposta depende do destino: se o modelo está conectado a ferramentas, funções e dados do seu sistema, use chamada de função (assunto do card de tool use); se o que se quer é estruturar a resposta ao usuário, use o formato estruturado. [[23]](https://platform.openai.com/docs/guides/structured-outputs)

## Termos Novos

- **Structured output** — recurso de API que restringe a resposta do modelo a um schema, para que o resultado seja válido e analisável pelo código.
- **Schema** — descrição formal da estrutura esperada de um dado: campos, tipos e valores permitidos.
- **JSON** — formato de texto, muito usado para aplicações trocarem dados, com objetos de pares chave-valor, listas, textos, números e booleanos.
- **Decodificação restrita** — geração em que, a cada passo, só tokens que mantêm a resposta dentro do schema podem ser sorteados (*constrained decoding*).
- **JSON mode** — modo mais antigo que garante apenas JSON válido, sem garantir que ele siga um schema.
- **JSON Schema** — padrão para descrever a estrutura de dados em JSON e validá-los.
- **Enum** — lista fechada de valores permitidos para um campo.
- **Recusa** — resposta em que o modelo se recusa a atender o pedido por motivo de segurança, e que pode não seguir o schema.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina pode continuar pedindo JSON no prompt, com ou sem JSON mode, ou adotar structured output com schema. Qual escolher, por quê, e quais os custos de adotar o schema?

   *Resposta:* Adotar structured output com schema. Pedir JSON no prompt não é garantia: no exemplo, cinco das sete respostas (B a F) quebram o código dela. O JSON mode garante só JSON válido, então resolveria B e C, mas não D, E nem F, e a OpenAI recomenda preferir o Structured Outputs sempre que possível. [[8]](https://platform.openai.com/docs/guides/structured-outputs) [[9]](https://platform.openai.com/docs/guides/structured-outputs) Os custos, na documentação da Anthropic na data de acesso: latência extra na primeira vez que o schema é usado, com cache de 24 horas, [[10]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) [[11]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) um prompt de sistema extra que aumenta os tokens de entrada [[12]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e um subconjunto do JSON Schema, sem schemas recursivos nem mínimo e máximo numéricos. [[13]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) [[14]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) Quando a saída é só uma palavra ou um texto para uma pessoa ler, o schema é custo sem ganho.

2. *Pergunta (falha ou armadilha):* Marina adotou o schema e passou a ler a resposta com `json.loads` sem validar nada, achando que a forma está garantida. Que casos ainda podem quebrar o código ou entregar resultado errado, e o que fazer?

   *Resposta:* A forma passa a ser garantida na maioria dos casos, mas não a verdade: a resposta G é um objeto válido com a fila `cancelamento` quando a certa seria `reembolso`. Uma recusa por segurança pode não seguir o schema, porque a mensagem de recusa tem precedência, [[17]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) uma resposta cortada pelo limite de tokens pode ficar incompleta e inválida, [[18]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e a capitalização de valores de enum pode escapar, então `Reembolso` e `reembolso` precisam ser comparados sem diferenciar maiúsculas de minúsculas. [[19]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) Marina deve olhar o motivo de parada da resposta antes de ler o JSON e validar no código com `jsonschema`, [[20]](https://json-schema.org/) onde também ficam as regras que o schema não expressa. A qualidade da classificação continua dependendo do prompt e de um conjunto de teste.

3. *Pergunta (número, limite ou caso novo):* Na simulação, quanta probabilidade estava fora do permitido no primeiro token e no valor da fila, o que acontece com `cancelamento` e `reembolso` depois da restrição e o que isso mostra sobre a resposta G? E o que o doc diz sobre um campo de prioridade de 1 a 5 e sobre muitos campos opcionais de comentário?

   *Resposta:* No primeiro token, 26,4% estava em começos que não são JSON e só sobra a chave de abertura. No valor da fila, 22,3% estava fora do enum (`devolucao` com 0,095 e `Reembolso` com 0,128), e esse peso é redistribuído. Depois disso `cancelamento` vai de 0,384 para 0,494 e `reembolso` de 0,284 para 0,366, então `cancelamento` continua à frente, e isso é o caso G: forma perfeita, fila errada. Um campo de prioridade com mínimo 1 e máximo 5 esbarra no fato de que restrições numéricas não são aceitas no schema enviado (na Anthropic, na data de acesso), [[14]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) então essa checagem fica no código. Cada parâmetro opcional dobra aproximadamente uma parte do espaço de estados da gramática, [[15]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) e o total de parâmetros opcionais é limitado a 24, [[16]](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) então muitos comentários opcionais esbarram nesse teto.

## Referências

1. Anthropic. *Structured outputs*, parágrafo de abertura. https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
2. OpenAI. *Structured model outputs*, parágrafo de abertura (JSON como formato de troca de dados). https://platform.openai.com/docs/guides/structured-outputs (acesso em 2026-12-12).
3. JSON Schema. *JSON Schema*, seção Why JSON Schema?. https://json-schema.org/ (acesso em 2026-12-12).
4. Anthropic. *Structured outputs*, seção Why use structured outputs (o que acontece sem o recurso). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
5. Anthropic. *Structured outputs*, seção Why use structured outputs (decodificação restrita). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
6. Anthropic. *Structured outputs*, seção How it works, passo 2 (parâmetro com o schema). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
7. OpenAI. *Structured model outputs*, parágrafo de abertura (recusas, respostas incompletas e regras de negócio). https://platform.openai.com/docs/guides/structured-outputs (acesso em 2026-12-12).
8. OpenAI. *Structured model outputs*, seção Structured Outputs vs JSON mode. https://platform.openai.com/docs/guides/structured-outputs (acesso em 2026-12-12).
9. OpenAI. *Structured model outputs*, seção Structured Outputs vs JSON mode (recomendação). https://platform.openai.com/docs/guides/structured-outputs (acesso em 2026-12-12).
10. Anthropic. *Structured outputs*, seção Grammar compilation and caching (latência da primeira requisição). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
11. Anthropic. *Structured outputs*, seção Grammar compilation and caching (cache de 24 horas). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
12. Anthropic. *Structured outputs*, seção Prompt modification and token costs. https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
13. Anthropic. *Structured outputs*, seção JSON Schema limitations (schemas recursivos). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
14. Anthropic. *Structured outputs*, seção JSON Schema limitations (restrições numéricas). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
15. Anthropic. *Structured outputs*, seção Tips for reducing schema complexity (parâmetros opcionais). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
16. Anthropic. *Structured outputs*, seção Schema complexity limits (limite de parâmetros opcionais). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
17. Anthropic. *Structured outputs*, seção Invalid outputs (recusas). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
18. Anthropic. *Structured outputs*, seção Invalid outputs (limite de tokens). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
19. Anthropic. *Structured outputs*, seção Invalid outputs (capitalização em enum). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
20. JSON Schema. *JSON Schema*, seção Why JSON Schema? (validação). https://json-schema.org/ (acesso em 2026-12-12).
21. Anthropic. *Structured outputs*, seção Feature compatibility (citações). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
22. Anthropic. *Structured outputs*, seção Feature compatibility (prefill). https://platform.claude.com/docs/en/build-with-claude/structured-outputs (acesso em 2026-12-12).
23. OpenAI. *Structured model outputs*, seção When to use Structured Outputs via function calling vs via text.format. https://platform.openai.com/docs/guides/structured-outputs (acesso em 2026-12-12).
