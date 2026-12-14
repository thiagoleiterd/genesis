---
status: verificado
etapas_criticas: [pergunta, chunks com id, resposta citada, ponteiro existe, trecho literal, sustenta, exibir fonte]
resumo_modulo: "Como fazer a resposta de um RAG apontar para o chunk e o trecho que a sustentam, e como conferir isso por programa. Mostra em dados sintéticos quatro jeitos de uma citação falhar (ponteiro inexistente, trecho inventado, chunk errado, trecho que existe mas não sustenta), o que a conferência automática não enxerga e por que apontar por posição quebra quando o chunk muda."
revisar_em: 2027-06-12
---

# Citações

## Definição

Uma **citação**, num RAG, é a ligação entre uma afirmação da resposta e o trecho da fonte que a sustenta: a resposta diz algo e aponta para o passo do texto fornecido onde o leitor pode conferir. O benchmark ALCE descreve a tarefa como exigir do modelo citações a um ou poucos trechos para cada afirmação que ele gera. [[1]](https://arxiv.org/html/2305.14627) Ela tem duas partes: o **ponteiro**, que diz onde está a fonte (o id de um chunk, uma posição em caracteres, uma página), e o **trecho citado**, o texto copiado da fonte que acompanha o ponteiro. A API da Anthropic descreve o objetivo assim: devolver os trechos exatos que sustentam cada afirmação, para que se possa verificar a resposta e mostrar as fontes ao usuário. [[2]](https://platform.claude.com/docs/en/build-with-claude/citations) É a versão estruturada da ideia de [ancoragem](../../01-fundamentos/alucinacao/README.md): em vez de só pedir que o modelo se prenda ao texto, a resposta carrega o rastro de onde cada frase veio.

## Exemplo Real

Marina, a desenvolvedora da loja virtual dos cards anteriores (cenário ilustrativo), seguiu o conselho do card de [alucinação](../../01-fundamentos/alucinacao/README.md): o assistente de suporte agora cita o trecho de cada afirmação, e um programa procura o trecho nos artigos. Aquela checagem tinha um limite que ela mesma anotou: encontrar o trecho não prova que ele sustenta a frase. Agora os chunks do [chunking](../chunking/README.md) chegam ao prompt com um id (`c1`, `c2`...), e o assistente responde cada afirmação com `[id]` e o trecho copiado. Marina quer saber quanto desse rastro dá para conferir sem ler cada conversa.

O exemplo é uma simulação pequena e toda sintética. Há 6 chunks, 8 perguntas e uma resposta escrita à mão para cada pergunta, *não gerada por um modelo*, com erros de citação de propósito. Cada resposta traz de 1 a 2 afirmações, no total 11, e 10 citações (uma afirmação ficou sem citar). O verificador faz três conferências em sequência: o id citado está entre os chunks que foram ao prompt; o trecho aparece literalmente no chunk (ignorando maiúsculas e espaços); e os números e nomes de plano da afirmação aparecem no chunk citado. A terceira é uma heurística (regra prática) barata, e não uma verificação de significado.

```python
def verificar(afirmacao, cid, trecho, contexto):
    if cid not in contexto:
        return 'ponteiro_inexistente'
    texto = norm(CHUNKS[cid][1])
    if norm(trecho) not in texto:
        return 'trecho_inventado'
    if any(t not in texto for t in termos_chave(afirmacao)):  # números e nomes de plano
        return 'nao_sustenta'
    return 'ok'
```

Executado em 2026-12-14 com Python 3.12 (imagem `python:3.12-slim`), só biblioteca padrão, num container de 256 MB, 1 CPU, 64 processos e sem rede, em 1,0 s. A última coluna é um rótulo que Marina atribuiu à mão, lendo cada citação:

| Pergunta | Afirmação resumida | Cita | Veredito do script | Sustenta de fato (rótulo manual) |
| --- | --- | --- | --- | --- |
| Q1 | Premium cobrado todo dia 5 | `c1` | ok | sim |
| Q2 | Acesso continua até o fim do ciclo | `c2` | ok | sim |
| Q2 | Cancelamento não gera multa | (nenhuma) | sem citação | não se aplica |
| Q3 | Reembolso em até 7 dias | `c3` | ok | sim |
| Q3 | Valor volta em 3 dias úteis | `c9` | ponteiro inexistente | não |
| Q4 | Premium cobrado todo dia 5 | `c1` | ok | sim |
| Q4 | Premium aceita boleto | `c1` | trecho inventado | não |
| Q5 | Básico cobrado todo dia 5 | `c1` | não sustenta | não |
| Q6 | Empresarial cobrado todo dia 10 | `c7` | não sustenta | não |
| Q7 | Confirmar os dados ou usar outro cartão | `c6` | ok | sim |
| Q8 | Ao cancelar o Premium, o valor é devolvido | `c2` | ok | não |

O script aprovou 6 das 10 citações e 6 das 11 afirmações tinham ao menos uma citação aprovada. No rótulo manual, só 5 das 10 citações sustentam de fato, e o script concordou com o rótulo em 9 das 10. A linha da Q8 passou em tudo e está errada. Isso deixa três dúvidas: o que cada falha significa, por que o script deixou a Q8 passar e o que acontece com o ponteiro quando o chunk muda depois de a citação ser gravada.

## Como Funciona na Prática

Para ter citações há dois caminhos. Marina usou o primeiro, a **citação por prompt**: o prompt pede ao modelo que escreva `[id]` e o trecho depois de cada afirmação, e o código da aplicação lê isso do texto. O outro é a **citação nativa**, um recurso da API do fornecedor que devolve as citações já em campos próprios, e que é comportamento específico de cada fornecedor. Na API da Anthropic, a resposta vem em blocos de texto, e cada bloco pode trazer uma afirmação e a lista das citações que a sustentam. [[23]](https://platform.claude.com/docs/en/build-with-claude/citations) O ponteiro muda com o tipo de documento: texto simples usa o intervalo de caracteres (contado a partir de 0), [[3]](https://platform.claude.com/docs/en/build-with-claude/citations) PDF usa o intervalo de páginas (a partir de 1) [[4]](https://platform.claude.com/docs/en/build-with-claude/citations) e documento de conteúdo customizado usa o intervalo de blocos. [[5]](https://platform.claude.com/docs/en/build-with-claude/citations) A Cohere usa outra convenção: os campos `start` e `end` de cada citação são o intervalo, dentro da *resposta*, da parte sustentada por uma fonte. [[6]](https://docs.cohere.com/docs/documents-and-citations) Duas APIs, dois sentidos para "posição": na primeira ela aponta para a fonte, na segunda para a resposta. Quem muda de fornecedor refaz essa parte do código.

A citação nativa também resolve parte do que Marina teve de escrever à mão. Na Anthropic, a API extrai o trecho citado direto do documento, e por isso as citações têm ponteiros válidos para os documentos enviados. [[7]](https://platform.claude.com/docs/en/build-with-claude/citations) Na comparação com o jeito por prompt, esse campo do trecho não conta nos tokens de saída, [[8]](https://platform.claude.com/docs/en/build-with-claude/citations) enquanto no assistente de Marina cada trecho copiado é saída paga. Em compensação, ligar as citações aumenta um pouco os tokens de entrada, por causa de acréscimos ao prompt de sistema e da divisão do documento. [[25]](https://platform.claude.com/docs/en/build-with-claude/citations) É uma vantagem descrita pelo próprio fornecedor, e vale conferir na documentação atual. Isso cobre as duas primeiras conferências do script (o ponteiro existe e o trecho é literal), mas a página fala de ponteiros válidos, e não de o trecho sustentar a frase: essa é a terceira conferência, e continua com você. Na receita da própria página para extrair campos com citações, o último passo também é conferir que cada campo tem valor e ao menos uma citação, porque a API não garante nenhum dos dois. [[11]](https://platform.claude.com/docs/en/build-with-claude/citations)

O primeiro nível, o do ponteiro, pegou a Q3: a resposta cita `c9`, e só `c1`, `c2` e `c3` foram ao prompt. Com a citação por prompt, o modelo pode escrever qualquer id. No segundo nível, o do trecho literal, caiu a Q4: "aceita boleto bancário e Pix" não existe em `c1`. O terceiro nível pegou as Q5 e Q6. Na Q5, a afirmação é sobre o plano Básico, mas o modelo citou `c1`, que é do Premium, e o trecho "debitado no cartão cadastrado todo dia 5" existe também em `c4`, o chunk do Básico, que estava no prompt (a data até está certa, a citação é que está no chunk errado). Na Q6, o trecho é literal e está no chunk certo, mas a frase diz "dia 10" e o chunk diz dia 5. Nas duas, a regra dos termos-chave viu que "básico" e "10" não aparecem no chunk citado.

A Q8 mostra o limite dessas conferências. O assistente responde que, ao cancelar o Premium, o valor pago é devolvido, e cita o trecho "o acesso continua até o fim do ciclo já pago", que existe em `c2`. A frase não tem número, o nome do plano aparece no chunk, e o script aprova. Só que o chunk fala de acesso, não de devolução. Conferir se um texto sustenta o outro é uma tarefa de **NLI** (*natural language inference*, inferência de linguagem natural): decidir se uma premissa implica uma hipótese. O ALCE, um benchmark (conjunto de testes) de citações, usa um modelo de NLI para conferir se uma afirmação é sustentada pelas suas citações, [[16]](https://arxiv.org/html/2305.14627) e define duas métricas. O **recall de citação** mede se a saída é inteiramente sustentada pelos trechos citados, [[14]](https://arxiv.org/html/2305.14627) e a **precisão de citação** identifica as citações irrelevantes. [[15]](https://arxiv.org/html/2305.14627) No exemplo de Marina, "afirmações com ao menos uma citação aprovada" (6 de 11) é uma versão grosseira do recall, e "citações aprovadas" (6 de 10, contra 5 de 10 no rótulo manual) é uma versão grosseira da precisão. A Q2 mostra o buraco do recall: "o cancelamento não gera multa" ficou sem citação alguma, e nenhuma checagem de ponteiro olha para o que não tem ponteiro.

Esses números dão uma ideia da escala do problema, mas não são comparáveis aos de Marina. Numa avaliação humana de quatro mecanismos de busca generativos em 2023, em média só 51,5% das frases eram totalmente sustentadas por suas citações e só 74,5% das citações sustentavam a frase associada. [[19]](https://arxiv.org/html/2304.09848) No ALCE, na base ELI5, mesmo os melhores modelos da época não tinham suporte completo das citações em 50% das vezes. [[18]](https://arxiv.org/html/2305.14627) São resultados de sistemas de 2023, e podem ter mudado. Servem para uma coisa: a citação existir na resposta não quer dizer que ela esteja certa, e a conferência precisa ser medida, não presumida.

Resta a terceira dúvida: o que o ponteiro guarda. Um id de chunk é o mais simples e basta quando o chunk é uma frase, como os de Marina. Quando o chunk é longo, o leitor teria de caçar o trecho dentro dele, e aí entram ponteiros mais finos. O padrão aberto do W3C para anotações, a Web Annotation Data Model, descreve vários jeitos de apontar para um trecho, e dois deles servem aqui. O **seletor por trecho** copia o trecho e guarda um pedaço do texto imediatamente antes (prefixo) e depois (sufixo), para distinguir cópias da mesma sequência de caracteres. [[20]](https://www.w3.org/TR/annotation-model/) O **seletor por posição** guarda o início e o fim em caracteres, e o padrão avisa que ele é muito frágil diante de mudanças no recurso. [[21]](https://www.w3.org/TR/annotation-model/) A demonstração de Marina mostra a fragilidade com os mesmos chunks. A citação de "todo dia 5" em `c1` foi gravada como posição (57, 67). Depois ela reindexou o chunk com um prefixo de contexto na frente (o [prefixo de contexto](../chunking/README.md) do card de chunking, `Premium > Cobrança: `), e a mesma posição passou a apontar para `'o cartão c'`. O seletor por trecho, com o prefixo e o sufixo gravados, achou o trecho de novo, agora na posição 77. É por isso que, ao guardar uma citação no banco ([vector database](../vector-database/README.md)), vale gravar também o id do chunk e o trecho, e conferir de novo na hora de mostrar.

O tamanho do chunk define o tamanho da menor coisa que dá para citar, a **granularidade da citação**. Na API da Anthropic, por padrão textos simples e PDFs são divididos em frases, [[22]](https://platform.claude.com/docs/en/build-with-claude/citations) e no documento de conteúdo customizado cada bloco que você manda é uma unidade, a menor que pode ser citada. [[9]](https://platform.claude.com/docs/en/build-with-claude/citations) O ALCE usou passagens de 100 palavras por serem mais fáceis de verificar por pessoas. [[17]](https://arxiv.org/html/2305.14627) A Cohere recomenda trechos curtos de documento, de 300 palavras ou menos. [[13]](https://docs.cohere.com/docs/documents-and-citations) São números de fornecedor e de um benchmark, e não regra: o ponto é que um chunk de 600 palavras citado como um todo deixa o leitor sem saber onde olhar, e é preciso decidir isso junto com o chunking. Por fim, a citação é um recurso que interage com outros. Na API da Anthropic, citações não podem ser usadas junto com [structured outputs](../../01-fundamentos/structured-output/README.md), [[10]](https://platform.claude.com/docs/en/build-with-claude/citations) e na Cohere o objeto de citação só aparece quando o modelo conseguiu usar os documentos fornecidos. [[12]](https://docs.cohere.com/docs/documents-and-citations) Resposta sem citação, então, é um sinal que a interface precisa tratar.

O que fazer com um veredito ruim é decisão de produto. A resposta pode ser regenerada, a afirmação sem sustentação pode ser removida, ou a conversa vai para um atendente, como o card de [alucinação](../../01-fundamentos/alucinacao/README.md) já recomenda para respostas sobre dinheiro e prazos. O que a interface não deve fazer é exibir uma citação não conferida como se fosse prova.

## Diagrama

![Como as citações funcionam: a pergunta traz chunks com id ao prompt; a resposta cita cada afirmação com um id e um trecho; o script confere se o id existe, se o trecho está literalmente no chunk e se o chunk sustenta a frase; só então a fonte é exibida; os riscos são frase sem citação, id inventado, trecho inventado e trecho que existe mas não sustenta](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

O desenho segue uma pergunta do cliente de Marina até a fonte exibida:

- *Pergunta:* o texto que chega, por exemplo "Que dia é cobrado o plano Premium?".
- *Chunks com id:* os chunks que a busca trouxe, cada um com um id (`c1`, `c2`...) que o modelo poderá citar.
- *Resposta citada:* a resposta do modelo, com `[id]` e o trecho depois de cada afirmação; a frase sem `[id]` é o primeiro risco (caixa vermelha abaixo).
- *Ponteiro existe:* primeira conferência, que vê se o id citado está entre os chunks enviados ao prompt; um id fora deles é inventado.
- *Trecho literal:* segunda conferência, que procura o trecho citado, palavra por palavra, no chunk apontado.
- *Sustenta:* terceira conferência, a mais difícil: no exemplo é uma regra de termos-chave (números e nomes de plano), e a caixa vermelha abaixo mostra o caso que ela deixa passar, que só um modelo de NLI ou uma pessoa pega.
- *Exibir fonte:* só a citação que passou pelas conferências aparece para o cliente.

## Trade-offs e Armadilhas Comuns

- A conferência automática é peneira, não prova. No exemplo, o script aprovou a Q8, que não está sustentada. Para decisões de dinheiro ou prazo, combine a peneira com um modelo de NLI, um segundo modelo ou uma pessoa, e meça a concordância deles com um rótulo manual, como o exemplo fez em pequeno (9 de 10).
- Cuidado com o ponteiro por posição. Se o chunk muda depois da gravação (reindexação, prefixo de contexto, correção de texto), a posição aponta para outro trecho sem dar erro. Guarde o id do chunk e o trecho, e use a posição só dentro do mesmo texto que a gerou.
- A citação nativa é conveniente e amarra você ao fornecedor. Formatos de ponteiro, regras de compatibilidade (como o conflito com structured outputs na Anthropic) e custo variam por API e mudam com o tempo; isole o formato do fornecedor numa camada do seu código.
- Citar demais não ajuda. O ALCE considera a precisão de citação importante para a satisfação de quem lê, porque ela reduz a revisão de trechos desnecessários, [[24]](https://arxiv.org/html/2305.14627) e o leitor que recebe cinco citações para uma frase passa a conferir o que não precisava.
- Quando a busca não traz o chunk certo, nenhuma citação conserta isso: o modelo cita o que recebeu. O que fica de fora do prompt é assunto da [busca vetorial](../busca-vetorial/README.md) e do [reranking](../reranking/README.md).
- Quando não usar: em conversa curta e de baixo risco, citar cada frase deixa a resposta pesada, e a permissão de dizer "não sei" já cobre boa parte do problema. Pedir citações também tem custo: mais saída para o modelo escrever (no jeito por prompt) e uma conferência para manter.
- Os formatos de API, os tamanhos recomendados e as medições citados aqui são de 2026-12-14 (ou da data do paper) e podem mudar. Confira na documentação e nos resultados atuais.

## Termos Novos

- **Citação** — ligação entre uma afirmação da resposta e o trecho da fonte que a sustenta, formada por um ponteiro e, em geral, pelo trecho citado.
- **Ponteiro** — parte da citação que diz onde está a fonte: o id de um chunk, uma posição em caracteres, uma página ou um bloco.
- **Trecho citado** — texto copiado da fonte que acompanha o ponteiro e que permite conferir a citação.
- **Citação por prompt** — jeito de obter citações em que o prompt pede ao modelo marcadores e trechos no texto da resposta, que o código da aplicação lê e confere.
- **Citação nativa** — recurso da API de um fornecedor que devolve as citações em campos próprios, com ponteiros e trechos já estruturados; o formato depende do fornecedor.
- **NLI** — *natural language inference*: tarefa de decidir se um texto (a premissa) implica outro (a hipótese); usada para conferir se uma citação sustenta uma afirmação.
- **Recall de citação** — fração das afirmações da resposta que são inteiramente sustentadas pelos trechos que elas citam.
- **Precisão de citação** — fração das citações que não são irrelevantes para a afirmação a que estão ligadas (em outra formulação, as que a sustentam).
- **Seletor por trecho** — ponteiro que copia o trecho e guarda um pedaço do texto antes e depois dele, e por isso continua achando o trecho quando o texto ao redor muda.
- **Seletor por posição** — ponteiro que guarda o início e o fim do trecho em caracteres, e por isso aponta para o lugar errado quando o texto muda.
- **Granularidade da citação** — tamanho da menor unidade que pode ser citada (a frase, o chunk, o bloco), definido pela divisão do documento.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina hoje usa a citação por prompt no assistente de suporte. Um colega propõe migrar para a citação nativa de um fornecedor. O que a nativa resolve, o que continua sendo responsabilidade de Marina e qual o custo de adotar?

   *Resposta:* Na API da Anthropic, o trecho citado é extraído direto do documento, e por isso as citações têm ponteiros válidos; [[7]](https://platform.claude.com/docs/en/build-with-claude/citations) esse campo não conta nos tokens de saída, [[8]](https://platform.claude.com/docs/en/build-with-claude/citations) enquanto no jeito por prompt cada trecho copiado é saída paga. Isso cobre as duas primeiras conferências do script (o ponteiro existe e o trecho é literal). Continua com Marina a terceira, saber se o trecho sustenta a frase, e também conferir que cada campo tem valor e ao menos uma citação, porque a API não garante nenhum dos dois. [[11]](https://platform.claude.com/docs/en/build-with-claude/citations) Os custos são um pequeno aumento nos tokens de entrada [[25]](https://platform.claude.com/docs/en/build-with-claude/citations) e a dependência do fornecedor: na Cohere, `start` e `end` apontam para a resposta e não para a fonte, [[6]](https://docs.cohere.com/docs/documents-and-citations) e na Anthropic as citações não funcionam junto com structured outputs. [[10]](https://platform.claude.com/docs/en/build-with-claude/citations) Por isso o formato do fornecedor deve ficar isolado numa camada do código.

2. *Pergunta (falha ou armadilha):* Outro colega propõe aprovar toda citação cujo trecho aparece literalmente no chunk e mostrar a fonte ao cliente. O que o exemplo do doc mostra que dá errado com essa regra, e o que fazer a respeito?

   *Resposta:* Na Q8, o assistente diz que, ao cancelar o Premium, o valor pago é devolvido, e cita "o acesso continua até o fim do ciclo já pago", que existe em `c2`. O trecho é literal, mas o chunk fala de acesso e não de devolução, e o script aprovou. Na Q5, o trecho também existe, mas está no chunk do Premium, e a frase é sobre o Básico. Conferir se um texto sustenta o outro é tarefa de NLI, e o ALCE usa um modelo de NLI para isso. [[16]](https://arxiv.org/html/2305.14627) Para dinheiro e prazos, combine a peneira com um modelo de NLI, um segundo modelo ou uma pessoa, e meça a concordância com um rótulo manual (no exemplo, 9 de 10). Se o veredito for ruim, regenere a resposta, remova a afirmação ou encaminhe a um atendente, e não exiba a citação não conferida como se fosse prova.

3. *Pergunta (número, limite ou caso novo):* Marina gravou a citação de "todo dia 5" no chunk `c1` como posição (57, 67) e depois reindexou o chunk com um prefixo de contexto. O que acontece com a citação gravada por posição, e como evitar o problema? Além disso, quantas das 10 citações o script aprovou e quantas sustentam de fato segundo o rótulo manual?

   *Resposta:* Com o prefixo `Premium > Cobrança: ` (20 caracteres), a mesma posição passou a apontar para `'o cartão c'`, sem nenhum erro, porque o seletor por posição é frágil diante de mudanças no texto. [[21]](https://www.w3.org/TR/annotation-model/) O seletor por trecho, que guarda o trecho com um prefixo e um sufixo, [[20]](https://www.w3.org/TR/annotation-model/) achou o trecho de novo, agora na posição 77. Para evitar o problema, grave também o id do chunk e o trecho, confira de novo na hora de mostrar e use a posição só dentro do mesmo texto que a gerou. O script aprovou 6 das 10 citações, e só 5 das 10 sustentam de fato no rótulo manual; os dois coincidiram em 9 das 10.


## Referências

1. Gao, T.; Yen, H.; Yu, J.; Chen, D. *Enabling Large Language Models to Generate Text with Citations*, seção 1 (Introduction). https://arxiv.org/html/2305.14627 (acesso em 2026-12-14).
2. Anthropic. *Citations*, parágrafo de abertura. https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
3. Anthropic. *Citations*, seção How citations work (documentos de texto simples). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
4. Anthropic. *Citations*, seção How citations work (PDFs). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
5. Anthropic. *Citations*, seção How citations work (conteúdo customizado). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
6. Cohere. *Documents and Citations*, texto depois do exemplo de resposta (intervalo na resposta). https://docs.cohere.com/docs/documents-and-citations (acesso em 2026-12-14).
7. Anthropic. *Citations*, seção Comparison with prompt-based approaches (ponteiros válidos). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
8. Anthropic. *Citations*, seção Token costs (trecho citado fora dos tokens de saída). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
9. Anthropic. *Citations*, seção Document types, Custom content documents (menor unidade citável). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
10. Anthropic. *Citations*, seção Feature compatibility (structured outputs). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
11. Anthropic. *Citations*, seção Get structured data with citations (conferir ao menos uma citação por campo). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
12. Cohere. *Documents and Citations*, texto depois do exemplo de resposta (quando o objeto de citação aparece). https://docs.cohere.com/docs/documents-and-citations (acesso em 2026-12-14).
13. Cohere. *Documents and Citations*, texto depois do exemplo de código (tamanho do trecho do documento). https://docs.cohere.com/docs/documents-and-citations (acesso em 2026-12-14).
14. Gao, T.; Yen, H.; Yu, J.; Chen, D. *Enabling Large Language Models to Generate Text with Citations*, seção 3.3 (recall de citação). https://arxiv.org/html/2305.14627 (acesso em 2026-12-14).
15. Gao, T.; Yen, H.; Yu, J.; Chen, D. *Enabling Large Language Models to Generate Text with Citations*, seção 3.3 (precisão de citação). https://arxiv.org/html/2305.14627 (acesso em 2026-12-14).
16. Gao, T.; Yen, H.; Yu, J.; Chen, D. *Enabling Large Language Models to Generate Text with Citations*, legenda da Figura 3 (NLI). https://arxiv.org/html/2305.14627 (acesso em 2026-12-14).
17. Gao, T.; Yen, H.; Yu, J.; Chen, D. *Enabling Large Language Models to Generate Text with Citations*, seção 2 (passagens de 100 palavras). https://arxiv.org/html/2305.14627 (acesso em 2026-12-14).
18. Gao, T.; Yen, H.; Yu, J.; Chen, D. *Enabling Large Language Models to Generate Text with Citations*, resumo (50% sem suporte completo). https://arxiv.org/html/2305.14627 (acesso em 2026-12-14).
19. Liu, N. F.; Zhang, T.; Liang, P. *Evaluating Verifiability in Generative Search Engines*, resumo (51,5% e 74,5%). https://arxiv.org/html/2304.09848 (acesso em 2026-12-14).
20. W3C. *Web Annotation Data Model*, seção 4.2.4 (Text Quote Selector). https://www.w3.org/TR/annotation-model/ (acesso em 2026-12-14).
21. W3C. *Web Annotation Data Model*, seção 4.2.5 (Text Position Selector). https://www.w3.org/TR/annotation-model/ (acesso em 2026-12-14).
22. Anthropic. *Citations*, seção How citations work, quadro Automatic chunking versus custom content (divisão em frases por padrão). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
23. Anthropic. *Citations*, seção How citations work, passo 3 (blocos de texto com citações). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
24. Gao, T.; Yen, H.; Yu, J.; Chen, D. *Enabling Large Language Models to Generate Text with Citations*, seção 3.3 (por que a precisão importa). https://arxiv.org/html/2305.14627 (acesso em 2026-12-14).
25. Anthropic. *Citations*, seção Token costs (aumento dos tokens de entrada). https://platform.claude.com/docs/en/build-with-claude/citations (acesso em 2026-12-14).
