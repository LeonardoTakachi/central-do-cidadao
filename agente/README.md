# agente/ — Agente de IA (Prompt and Artificial Intelligence)

Assistente sobre documentos pessoais (RG, CPF, título, carteira de trabalho, certidões e CNH) que responde **só** com as fichas fictícias da Central do Cidadão de Aurora (`fichas/FC-01` a `FC-07`), cita a ficha e a data de verificação e nunca pede nem guarda dados pessoais.

> **Origem:** o trabalho original foi feito num notebook no Kaggle ([gs-prompt-ia](https://www.kaggle.com/code/leotakachi/gs-prompt-ia)), com interface em Gradio. Esta pasta é uma **reconstrução em scripts Python** a partir das decisões documentadas do trabalho (base, proteções, grafo, prompt v3 e juiz), para poder ser chamada pela API da Central. O notebook continua sendo a versão entregue e avaliada.

## Arquitetura

```mermaid
graph TD
  proteger --> |válida| buscar
  proteger --> |inválida| resposta_invalida
  buscar --> gerar
  gerar --> revisar
  resposta_invalida --> aviso
  revisar --> aviso
```

| Nó | O que faz | Usa IA? |
|---|---|---|
| `proteger` | Valida a entrada, mascara CPF, RG, e-mail, CEP, telefone, endereço e números longos, detecta prompt injection | Não |
| `buscar` | Busca por palavras-chave com peso IDF; fichas com ≥ 45% da pontuação da melhor, no máximo 2 | Não |
| `gerar` | LLM `openai/gpt-oss-120b` no Groq (temperature 0) com o prompt v3; sem chave, modo offline extrativo | Sim |
| `revisar` | Mascara dados na saída, bloqueia vazamento do prompt, acrescenta a citação se faltar | Não |
| `aviso` | Acrescenta o aviso fixo de "não é canal oficial" | Não |

Sem checkpointer: nenhuma memória, histórico ou log de mensagens.

## O que mudou em relação ao notebook

- **Busca:** palavra-chave presente em 3 ou mais fichas (ex.: "segunda via") passou a ter peso reduzido, e o corte foi de 50% para 45%. Assim, "segunda via do RG" não traz mais a ficha de certidões junto.
- **Prompt:** a regra 4 não força mais "Sim/Não" no início (corrige os erros de polaridade dos ids 3 e 10) e a regra 10 preserva as frases sobre os limites do assistente (id 26). Eram as melhorias anotadas como trabalho futuro.
- **Juiz:** ganhou uma checagem de polaridade por código.
- **Modo offline:** sem `GROQ_API_KEY` ou se o Groq falhar, o agente devolve os trechos da ficha mais ligados à pergunta. Não inventa, mas é menos fluente. É também o plano B da Central.

## Como rodar

```bash
cd agente
pip install -r ../requirements.txt
export GROQ_API_KEY=...        # opcional; sem ela roda no modo offline
python agente.py               # conversa no terminal
python juiz.py                 # LLM as a Judge nas 26 mensagens (precisa da chave)
python -m pytest tests -q      # testes em modo offline
```

## Resultados do trabalho entregue (notebook, 17/11/2026)

- Golden dataset (juiz + conferência manual): v1 = 22/26 (85%), v3 = 23/26 (88%).
- Testes com 5 pessoas: acerto de 12/15 (80%), facilidade média de 4,0/5.
