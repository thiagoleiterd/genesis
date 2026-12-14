---
status: verificado
etapas_criticas: [mensagem com PII, detector, entidades detectadas, mascaramento, prompt sanitizado, modelo, log sem PII]
resumo_modulo: "PII em mensagens de suporte vaza para prompts, logs e índices; detectar e mascarar antes do LLM e da gravação reduz exposição. Usa fluxo estilo Presidio com aviso de que automação não é completa."
revisar_em: 2027-06-14
---

# PII

## Definição

**PII** (Personally Identifiable Information, informação pessoal identificável) é qualquer dado que identifique ou permita identificar uma pessoa viva — nome com CPF, e-mail pessoal, endereço, identificadores de saúde ou financeiros. [[3]](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/) [[6]](https://commission.europa.eu/law/law-topic/data-protection/reform/what-personal-data_en) Em aplicações com LLM, esse material entra facilmente em prompts, histórico, logs e bases de [RAG](../../02-rag/reranking/README.md); a OWASP classifica a divulgação como risco LLM02. [[5]](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)

## Exemplo Real

No chat de entregas, o cliente escreve: “Sou Maria, CPF 529.982.247-25, maria.silva@loja.com — cadê o pedido 4821?”. Marina (cenário ilustrativo) precisa responder sobre o pedido sem enviar identificadores ao provedor do modelo nem gravá-los em plaintext no log.

O script `.cache/examples/pii.py` rodou em 2026-12-14 com `make example F=.cache/examples/pii.py` (Python 3.11.15, biblioteca padrão, 256 MB, 1 CPU, 60 s, sem rede). Ele simula um **detector** por regex e **mascaramento** antes do prompt — sem instalar Presidio no laboratório:

```json
{"cpf_count": 1, "email_count": 1, "original_len": 85, "masked_len": 81, "masked_preview": "Cliente Maria (CPF [CPF_REDACTED], [EMAIL_REDACTED]) pediu status do pedido 4821."}
```

Uma ocorrência de CPF e uma de e-mail foram substituídas; o pedido 4821 permanece para a tool `consultar_pedido`. Em produção, Marina usaria Presidio Analyzer e Anonymizer ou integração equivalente nos [guardrails](../guardrails/README.md) de saída também. [[1]](https://github.com/data-privacy-stack/presidio) O projeto alerta que detecção automática não garante achar todo dado sensível. [[2]](https://github.com/data-privacy-stack/presidio)

## Como Funciona na Prática

O fluxo começa na mensagem com PII colada pelo usuário ou colhida por tool. Antes de montar o prompt, um **detector** (regex, NER ou serviço como Presidio) lista entidades detectadas — CPF, e-mail, telefone. [[1]](https://github.com/data-privacy-stack/presidio) A etapa de **mascaramento** aplica operadores: substituir por token, truncar ou pseudonimizar, gerando o **prompt sanitizado** que segue para o modelo. [[4]](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/) A OWASP recomenda tokenização e redação antes do processamento e saneamento para treino. [[4]](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)

Do outro lado, o log sem PII grava IDs internos (pedido 4821) em vez de documentos. Guardrails de saída evitam que o modelo repita CPF na resposta. Lembrete: restrições só no prompt do modelo podem ser contornadas por [prompt injection](../prompt-injection/README.md); mascarar na entrada e controlar logs é mais confiável que pedir “não revele CPF”. [[3]](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)

Definições legais variam (GDPR fala em dado pessoal identificável); o princípio operacional é o mesmo: minimizar o que cruza fronteiras do provedor de IA. [[6]](https://commission.europa.eu/law/law-topic/data-protection/reform/what-personal-data_en)

## Diagrama

![PII: detector encontra entidades na mensagem, mascaramento produz prompt sanitizado para o modelo e log sem identificadores](diagram.svg)

[Abrir no Excalidraw](diagram.excalidraw)

- *Mensagem com PII:* texto bruto do cliente ou tool.
- *Detector:* regex, Presidio ou modelo de NER.
- *Entidades detectadas:* tipos e posições (CPF, e-mail).
- *Mascaramento:* operadores que redigem ou pseudonimizam.
- *Prompt sanitizado:* o que o LLM efetivamente lê.
- *Modelo:* gera resposta com menos risco de repetir segredo.
- *Log sem PII:* observabilidade sem plaintext de documento.

## Trade-offs e Armadilhas Comuns

- Regex sozinha perde formatos atípicos; combine camadas e revisão humana em dados sensíveis.
- Mascarar e depois desmascarar no tool result devolve o risco — política única ponta a ponta.
- Confiar 100% no Presidio ignora o aviso oficial de cobertura incompleta. [[2]](https://github.com/data-privacy-stack/presidio)
- Indexar tickets inteiros em vetorial sem redação replica PII em embeddings.
- Os contadores `1` CPF / `1` e-mail e comprimentos 85→81 são do mock (valores sujeitos a mudança a partir de 2026-12-14).

## Termos Novos

- **PII** — informação que identifica ou permite identificar uma pessoa natural viva.
- **Detector** — componente que localiza entidades sensíveis em texto ou imagem antes do processamento.
- **Mascaramento** — substituição ou ofuscação de valores sensíveis por tokens seguros no fluxo.
- **Prompt sanitizado** — mensagem enviada ao modelo depois de remover ou redigir PII.

## Quiz

Três perguntas sobre o conteúdo deste doc, respondidas pela IA só com base nele.

1. *Pergunta (decisão ou trade-off):* Marina pode confiar só no prompt “nunca cite CPF” em vez do mascaramento do exemplo?

   *Resposta:* Não como controle principal: a OWASP diz que restrições no system prompt podem ser ignoradas ou contornadas via prompt injection; sanitização e redação antes do processamento são mitigação recomendada. [[3]](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/) [[4]](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)

2. *Pergunta (falha ou armadilha):* Por que o doc cita o aviso do Presidio sobre garantia?

   *Resposta:* Porque detecção automática pode deixar passar informação sensível; organizações precisam de camadas extras e processo, não só uma ferramenta. [[2]](https://github.com/data-privacy-stack/presidio)

3. *Pergunta (número ou caso novo):* No JSON do experimento, quantas entidades de CPF e e-mail foram encontradas e o que restou na prévia mascarada sobre o pedido?

   *Resposta:* `cpf_count` 1 e `email_count` 1; a prévia mantém “pedido 4821” com CPF e e-mail substituídos por `[CPF_REDACTED]` e `[EMAIL_REDACTED]`.

## Referências

1. Data Privacy Stack. *Presidio*. https://github.com/data-privacy-stack/presidio (acesso em 2026-12-14).
2. Data Privacy Stack. *Presidio — disclaimer*. https://github.com/data-privacy-stack/presidio (acesso em 2026-12-14).
3. OWASP Gen AI Security Project. *LLM02 — sensitive data*. https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/ (acesso em 2026-12-14).
4. OWASP Gen AI Security Project. *LLM02 — tokenization and redaction*. https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/ (acesso em 2026-12-14).
5. OWASP Gen AI Security Project. *LLM02 — PII leakage*. https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/ (acesso em 2026-12-14).
6. European Commission. *What is personal data?*. https://commission.europa.eu/law/law-topic/data-protection/reform/what-personal-data_en (acesso em 2026-12-14).