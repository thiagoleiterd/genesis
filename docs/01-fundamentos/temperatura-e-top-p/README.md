---
status: verificado
etapas_criticas: [logits, temperatura, softmax, top-p, sorteio]
resumo_modulo: "Os dois controles do sorteio do próximo token: a temperatura reformata as probabilidades e o top-p corta a cauda improvável. Explicam por que a mesma pergunta pode dar respostas diferentes."
revisar_em: 2027-06-10
---

# Temperatura e top-p

## Definição

A **amostragem** é o passo em que o modelo de linguagem decide qual [token](../tokens/README.md) vem a seguir: em vez de pegar sempre o mais provável, ele sorteia um token de acordo com as probabilidades que ele mesmo calculou. [[1]](https://arxiv.org/html/1904.09751) A **temperatura** e o **top-p** são os dois controles mais comuns desse sorteio. A temperatura é um número que reformata as probabilidades: valores baixos concentram o sorteio nos tokens mais prováveis. [[2]](https://arxiv.org/html/1904.09751) O top-p é um limiar de probabilidade acumulada: o modelo ordena os tokens do mais para o menos provável, guarda os primeiros até a soma das probabilidades passar do limiar e sorteia só entre eles, o grupo que o paper chama de *núcleo* (daí o outro nome da técnica, *nucleus sampling*). [[3]](https://arxiv.org/html/1904.09751)

## Exemplo Real

Marina, a desenvolvedora da loja virtual do card de tokens (cenário ilustrativo), já sabe quantos tokens os tickets custam e agora põe o modelo para classificá-los: ele responde `Categoria:` seguido de um rótulo. Ela manda o mesmo ticket, "quero cancelar a assinatura e receber o reembolso", várias vezes e recebe respostas diferentes: umas vezes `Cancelamento`, outras `Reembolso`. O ticket é ambíguo, mas ela esperava ao menos que a mesma entrada desse a mesma saída.

Para entender o que acontece, Marina simula só a escolha do rótulo. O modelo calcula uma pontuação bruta para cada candidato, os **logits** (um número por token, que pode ser negativo e ainda não é probabilidade). Uma função chamada **softmax** converte os logits em probabilidades que somam 1. Os logits abaixo foram escolhidos para o exemplo e não saem de um modelo real; a conta e o sorteio, sim, foram executados (Python 3 com `numpy` 2.4.6, em 2026-12-12), com 1.000 sorteios por configuração:

```python
import numpy as np

rotulos = ['Cancelamento', 'Reembolso', 'Cobrança', 'Dúvida', 'Outro']
logits = np.array([3.0, 2.6, 1.0, 0.2, -0.5])  # ilustrativos


def softmax(z, t=1.0):
    e = np.exp((z - z.max()) / t)
    return e / e.sum()


def nucleo(p, top_p):
    ordem = np.argsort(-p)
    n = np.searchsorted(np.cumsum(p[ordem]), top_p) + 1
    q = np.zeros_like(p)
    q[ordem[:n]] = p[ordem[:n]]
    return q / q.sum()


rng = np.random.default_rng(42)
for nome, p in [
    ('t=1.0', softmax(logits, 1.0)),
    ('t=0.5', softmax(logits, 0.5)),
    ('t=0.2', softmax(logits, 0.2)),
    ('t=1.0 e top-p=0.9', nucleo(softmax(logits, 1.0), 0.9)),
]:
    sorteios = rng.choice(len(p), size=1000, p=p)
    print(nome, np.bincount(sorteios, minlength=len(p)).tolist())

# t=1.0 [530, 353, 68, 31, 18]
# t=0.5 [674, 307, 15, 3, 1]
# t=0.2 [883, 117, 0, 0, 0]
# t=1.0 e top-p=0.9 [560, 362, 78, 0, 0]
```

Cada lista conta quantas vezes saiu cada rótulo, na ordem `Cancelamento`, `Reembolso`, `Cobrança`, `Dúvida`, `Outro`. Com a temperatura em 1,0, o mesmo ticket virou `Reembolso` em 353 de 1.000 sorteios, e rótulos improváveis como `Dúvida` e `Outro` apareceram em 49. Baixar a temperatura para 0,2 deixou a resposta bem mais estável, mas ainda houve 117 `Reembolso`. Marina fica com duas perguntas: o que a temperatura e o top-p fazem exatamente, e por que baixar a temperatura não zera a variação.

## Como Funciona na Prática

A variação que Marina viu não é um defeito: o modelo não devolve "a" resposta, devolve uma distribuição de probabilidades sobre os tokens possíveis, e a API sorteia dela. O sorteio direto, sem nenhum ajuste, tem um problema conhecido. Os autores do trabalho que propôs o top-p chamam de **cauda** não confiável da distribuição o grupo de dezenas de milhares de tokens pouco prováveis que, somados, acabam pesando demais. [[4]](https://arxiv.org/html/1904.09751) No exemplo de Marina, `Dúvida` e `Outro` são a cauda: juntas valem uns 5% de probabilidade com temperatura 1,0.

A primeira ferramenta contra isso é a temperatura. Ela entra na conta antes da softmax: cada logit é dividido por `t`, e é isso que a função `softmax` do código faz. [[5]](https://arxiv.org/html/1904.09751) Com `t` menor que 1, as diferenças entre os logits aumentam e a probabilidade se concentra nos primeiros colocados. No exemplo, `Cancelamento` passa de 53% (t = 1,0) para 68% (t = 0,5) e 88% (t = 0,2), e a cauda some. Só que a concentração nunca é total, porque `Reembolso` tem um logit próximo e continua com 12% mesmo em 0,2. Esse é o limite da temperatura: ela deixa o sorteio mais previsível, mas não troca o sorteio por uma escolha fixa. E baixá-la tem preço: a análise citada pelo paper aponta que a qualidade melhora, mas a diversidade cai. [[6]](https://arxiv.org/html/1904.09751)

A segunda ferramenta é o top-p, que ataca a cauda diretamente. Em vez de reformatar todas as probabilidades, ele descarta de uma vez os tokens que ficam fora do grupo dos mais prováveis: o conjunto sorteado se ajusta dinamicamente ao formato da distribuição em cada passo. [[7]](https://arxiv.org/html/1904.09751) Com `top_p = 0,9`, `Cancelamento` (52,7%) e `Reembolso` (35,3%) somam 88%, ainda abaixo do limiar, então `Cobrança` (7,1%) entra e o total passa de 95%. `Dúvida` e `Outro` ficam de fora: nas 1.000 execuções, saíram zero vezes. Os três sobreviventes têm as probabilidades reescaladas para somar 1 de novo, [[8]](https://arxiv.org/html/1904.09751) e é daí que vêm os 55,4%, 37,1% e 7,5% que o código sorteia. Repare na diferença de comportamento: o top-p não tornou a escolha entre `Cancelamento` e `Reembolso` mais previsível (a proporção quase não mudou, 560 contra 362), só eliminou os rótulos absurdos.

Na API de um fornecedor real, esses controles aparecem como parâmetros. A Anthropic, por exemplo, nos modelos que ainda os aceitam (veja a última armadilha), define `temperature` entre 0,0 e 1,0, com padrão 1,0, e recomenda valores perto de 0,0 para tarefas analíticas ou de múltipla escolha e perto de 1,0 para tarefas criativas. [[9]](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py) A mesma documentação avisa que, mesmo com `temperature` em 0,0, o resultado não é totalmente determinístico (a mesma entrada pode render saídas diferentes), [[10]](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py) o que fecha a segunda pergunta de Marina: baixar a temperatura reduz a variação, mas não a garante. Esses valores são específicos desse fornecedor e podem mudar.

## Diagrama

![Do logit ao próximo token: a temperatura divide os logits, a softmax os converte em probabilidades, o top-p mantém só o núcleo e o sorteio escolhe o token](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

Lendo da esquerda para a direita, o desenho segue a escolha do rótulo no exemplo de Marina:

- *Logits:* as pontuações brutas que o modelo calcula para cada rótulo candidato, ainda sem forma de probabilidade.
- *Temperatura:* divide cada logit por `t`; com `t` baixo, as diferenças entre os rótulos aumentam (caixa amarela, o primeiro controle que Marina pode girar).
- *Softmax:* converte os logits ajustados em probabilidades que somam 1.
- *Top-p:* ordena os rótulos do mais para o menos provável e guarda só os primeiros, até a soma passar do limiar (caixa amarela, o segundo controle); o resto, a cauda improvável, é descartado (caixa vermelha).
- *Sorteio:* escolhe um dos rótulos que sobraram, de acordo com as probabilidades reescaladas, e entrega o próximo token. Como é um sorteio, a resposta ainda pode variar entre execuções (caixa vermelha), mesmo com os dois controles ajustados.

## Trade-offs e Armadilhas Comuns

Voltando ao classificador de Marina, quatro cuidados valem anotação.

- Baixar a temperatura ajuda na classificação, mas não substitui um teste. Com 0,2 o exemplo ainda errou o rótulo mais provável em 12% dos sorteios, e a própria Anthropic diz que 0,0 não é determinístico. [[10]](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py) Se a resposta precisa ser estável, rode vários tickets reais, sobretudo os ambíguos, cada um várias vezes, como no código, e olhe a distribuição dos rótulos: um ticket estável não prova que os outros sejam.
- Para texto criativo, não baixe demais. No experimento do paper (geração de texto aberto com o GPT-2 Large, de 2019), temperaturas abaixo de 0,9 aumentaram muito a repetição. [[13]](https://arxiv.org/html/1904.09751) Subir demais também custa: o mesmo trabalho observa que, para a temperatura deixar de repetir, ela precisa ser muito alta, e isso prejudica a coerência (que o paper mede por perplexidade alta). [[14]](https://arxiv.org/html/1904.09751) Esses resultados são de um modelo antigo e de uma tarefa específica, então servem como alerta, não como regra.
- Não ajuste temperatura e top-p ao mesmo tempo: a documentação da Anthropic manda alterar um ou outro. [[11]](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py)
- O controle pode nem existir. A documentação da Anthropic diz que `temperature`, `top_p` e `top_k` não são suportados nos modelos Claude 4.7 e posteriores nem no Claude Mythos Preview, nem em qualquer modelo a partir da versão de API `2026-10-21`, e orienta guiar o comportamento pelo prompt. [[12]](https://platform.claude.com/docs/en/build-with-claude/working-with-messages) Antes de planejar uma estratégia em cima desses parâmetros, confira o que o modelo escolhido e a versão da API aceitam.

## Termos Novos

- **Amostragem** — passo em que o modelo sorteia o próximo token de acordo com as probabilidades que calculou, em vez de pegar sempre o mais provável.
- **Temperatura** — número que reformata as probabilidades antes do sorteio: valores baixos concentram a escolha nos tokens mais prováveis.
- **Top-p** — limiar de probabilidade acumulada: só os tokens mais prováveis cuja soma alcança o limiar entram no sorteio.
- **Logits** — pontuações brutas que o modelo calcula para cada token, antes de virarem probabilidades.
- **Softmax** — função que converte os logits em probabilidades que somam 1.
- **Cauda** — conjunto de tokens individualmente improváveis que, somados, acabam pesando demais na distribuição.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina tem dois cenários no mesmo produto: no primeiro, o modelo classifica tickets em categorias; no segundo, escreve sugestões de resposta ao cliente e ela quer variedade. Como configurar temperatura e top-p em cada um, qual o custo de errar em cada um e o que ela faz se o modelo não aceitar esses parâmetros?

   *Resposta:* No classificador, temperatura perto de 0,0, que a Anthropic recomenda para tarefas analíticas; nas sugestões, perto de 1,0, recomendada para tarefas criativas. [[9]](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py) Em cada cenário ela mexe em um controle só, porque a documentação manda alterar temperatura ou top-p, não os dois. [[11]](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py) Errar no classificador deixa rótulos improváveis saírem: no exemplo, com temperatura 1,0, `Dúvida` e `Outro` saíram 49 vezes em 1.000. Errar nas sugestões custa nos dois sentidos: temperatura baixa demais aumenta a repetição (abaixo de 0,9, no experimento do paper) [[13]](https://arxiv.org/html/1904.09751) e alta demais prejudica a coerência. [[14]](https://arxiv.org/html/1904.09751) Se o modelo não aceitar os parâmetros, como os Claude 4.7 e posteriores, ela guia o comportamento pelo prompt e confere o que o modelo e a versão da API aceitam. [[12]](https://platform.claude.com/docs/en/build-with-claude/working-with-messages)

2. *Pergunta (falha ou armadilha):* Marina rodou o mesmo ticket 20 vezes com `temperature` em 0,0 e viu o mesmo rótulo nas 20, então concluiu que a classificação era estável. Duas semanas depois, em produção, tickets quase iguais recebem rótulos diferentes. O que pode explicar isso, em que armadilha ela caiu e o que deveria ter feito no teste?

   *Resposta:* Ela tratou o 0,0 como garantia de determinismo, mas a própria Anthropic avisa que, mesmo com 0,0, o resultado não é totalmente determinístico. [[10]](https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py) No exemplo, até com temperatura 0,2 o rótulo vizinho saiu 117 vezes em 1.000. Além disso, testar um ticket só mostra a estabilidade dele, não a dos outros, e os ambíguos são os mais sujeitos a variar. No teste, ela deveria ter rodado vários tickets reais, sobretudo os ambíguos, cada um várias vezes, como no código do exemplo, e olhado a distribuição dos rótulos.

3. *Pergunta (número, limite ou caso novo):* No exemplo, com temperatura 1,0, os rótulos têm probabilidades de cerca de 52,7%, 35,3%, 7,1%, 3,2% e 1,6%. Marina usa só o top-p, com `top_p` igual a 0,85. Quais rótulos entram no sorteio, qual passa a ser a probabilidade de `Reembolso` depois da reescala e isso deixou a escolha entre `Cancelamento` e `Reembolso` mais previsível?

   *Resposta:* Entram `Cancelamento` e `Reembolso`: o primeiro sozinho (52,7%) fica abaixo de 85%, e os dois juntos somam 88%, que passa do limiar. [[3]](https://arxiv.org/html/1904.09751) Depois da reescala, `Reembolso` vale 35,3 ÷ 88 ≈ 40,1% (e `Cancelamento`, cerca de 59,9%). [[8]](https://arxiv.org/html/1904.09751) A escolha entre os dois não ficou mais previsível: a razão entre eles continua em cerca de 1,5, porque a reescala divide os dois pelo mesmo número. O top-p só elimina a cauda. Para estabilizar essa disputa, o controle é a temperatura, que ainda assim não zera a variação (com 0,2, `Reembolso` manteve 12%).

## Referências

1. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 1 (parágrafo sobre pure sampling). https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
2. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 3.3 (Sampling with Temperature). https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
3. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 3.1 (Nucleus Sampling). https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
4. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 1 (parágrafo sobre a unreliable tail). https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
5. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 3.3, equação 4. https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
6. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 3.3. https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
7. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 3.1. https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
8. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 3.1, equação 3. https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
9. Anthropic. *anthropic-sdk-python*, `message_create_params.py` (commit 49d639a6), docstring de `temperature`. https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py (acesso em 2026-12-12).
10. Anthropic. *anthropic-sdk-python*, `message_create_params.py` (commit 49d639a6), docstring de `temperature`. https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py (acesso em 2026-12-12).
11. Anthropic. *anthropic-sdk-python*, `message_create_params.py` (commit 49d639a6), docstring de `top_p`. https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/49d639a6/src/anthropic/types/message_create_params.py (acesso em 2026-12-12).
12. Anthropic. *Using the Messages API*, seção "Basic request and response". https://platform.claude.com/docs/en/build-with-claude/working-with-messages (acesso em 2026-12-12).
13. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 5.2, legenda da Figura 9. https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
14. Holtzman, A. et al. *The Curious Case of Neural Text Degeneration*, seção 5.3 (Repetition). https://arxiv.org/html/1904.09751 (acesso em 2026-12-12).
