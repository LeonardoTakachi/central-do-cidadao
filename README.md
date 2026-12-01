# Central do Cidadão Inteligente

Totem de atendimento ao cidadão com assistente de IA, e um painel para a prefeitura. O projeto junta, num repositório só, os 8 trabalhos da Global Solution 2026.2 (Ciência da Computação, FIAP, turma 1CCPZ).

> **Aviso:** protótipo educacional. Não é canal oficial de nenhum órgão. As fichas de documentos (Central do Cidadão de Aurora) e os dados de frota são fictícios.

## Integrantes

| Nome completo | RM |
|---|---|
| Leonardo Takachi | RM 569066 |
| Giovane Salazar | RM 570396 |

## Módulos

| Pasta | Disciplina | O que faz | Origem |
|---|---|---|---|
| [`api/`](api/) | — (integração) | API FastAPI que liga o totem e o painel a todos os módulos | Fase 1 |
| [`agente/`](agente/) | Prompt and Artificial Intelligence | Agente LangGraph sobre documentos pessoais, com proteções, juiz LLM e golden dataset | Reconstruído do notebook do Kaggle |
| [`busca/`](busca/) | Pensamento Computacional e Automação com Python | Assistente de terminal sobre direitos do consumidor (JSON, 3 classes, busca por pontuação) | Entrega original |
| [`cadastro/`](cadastro/) | Data Structures and Algorithms | CRUD de serviços sobre lista encadeada própria, Merge Sort e análise Big-O | Entrega original |
| [`regras/`](regras/) | Computer Science | "Meu voto é obrigatório?": P = A, O = B·C'·D | Gerado a partir do relatório |
| [`iot/`](iot/) | Computer Organization and Architecture | Monitor de vagas com Raspberry Pi Pico no Wokwi | Regenerado do mapa de pinos |
| [`energia/`](energia/) | Soluções em Energias Renováveis e Sustentáveis | Gasto do chuveiro elétrico, hábito × aquecedor solar, assistente de energia | Entrega original |
| [`frota/`](frota/) | Modelagem Matemática e Computacional | Sistema linear da frota e redistribuição por transformação linear | Gerado a partir do enunciado |
| [`api/`](api/) | Integração | API FastAPI que liga os módulos às telas | Fases 1 a 3 |
| [`web/`](web/) | Integração | Totem do cidadão e painel do gestor (Streamlit) | Fase 3 |
| [`indicadores/`](indicadores/) | Modelagem Linear para Aprendizado de Máquina | Probabilidade, testes de hipótese e regressões sobre os atendimentos | Gerado, com dados simulados |

Os trabalhos entregues continuam nos repositórios e no notebook originais. Esta pasta é a base da versão integrada.

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python rodar_testes.py                                  # testes de todas as pastas
```

### Totem e painel

Para o agente usar a IA, crie um arquivo `.env` na raiz do projeto (ele fica fora do git):

```
GROQ_API_KEY=sua_chave
```

A API lê esse arquivo sozinha ao iniciar. Sem `.env`, ou sem a chave, o agente responde no modo offline (só com as fichas, sem inventar). Para conferir, abra http://127.0.0.1:8000: o campo `agente` diz "com IA (Groq)" ou "modo offline".

Precisa de dois terminais (o totem e o painel só falam com a API):

```bash
cd api && uvicorn main:app          # terminal 1: API em http://127.0.0.1:8000
streamlit run web/totem.py          # terminal 2: totem do cidadão
streamlit run web/painel.py         # (ou) painel do gestor
```

Para a API ficar em outro endereço, defina `API_URL` antes do `streamlit run`. Os atendimentos avaliados no totem ficam em `dados/central.sqlite3` (fora do git) e aparecem no painel.

| Totem: Documentos | Totem: Vagas ao vivo | Totem: Energia |
|---|---|---|
| ![Totem, tela Documentos](docs/telas/totem_documentos.png) | ![Totem, tela Vagas](docs/telas/totem_vagas.png) | ![Totem, tela Energia](docs/telas/totem_energia.png) |

| Painel: visão geral | Painel: frota e energia |
|---|---|
| ![Painel, visão geral](docs/telas/painel_visao_geral.png) | ![Painel, frota e energia](docs/telas/painel_frota_energia.png) |

### Cada módulo sozinho

Cada pasta tem o seu README com "como rodar". Os pontos de entrada:

| Pasta | Comando |
|---|---|
| api | `uvicorn main:app --reload` e abra http://127.0.0.1:8000/docs |
| web | `streamlit run web/totem.py` ou `streamlit run web/painel.py` (com a API ligada) |
| agente | `python agente.py` (com `GROQ_API_KEY` usa a IA; sem ela, modo offline) |
| busca | `python main.py` |
| cadastro | `python main.py` |
| regras | `python voto.py` |
| energia | `python assistente_energia.py` |
| frota | `python frota.py` |
| indicadores | `python analise.py` |
| iot | no Wokwi (ver `iot/README.md`) |

## Estado do plano

| Fase | Situação |
|---|---|
| 0. Juntar o código | Concluída: 8 pastas |
| 1. API única (FastAPI) | Concluída: 17 rotas, 151 testes passando no total |
| 2. Agente com ferramentas | Concluída: roteador, 6 ferramentas, auditor e polaridade por código. Juiz: 34/39 (originais 23/26, novas 11/13) |
| 3. Totem e painel (Streamlit) | Telas e rotas prontas (499 testes no total). Falta o teste com uma pessoa de fora |
| 4. IoT ao vivo | Próxima |
| 5. Testes com usuários, dados e vídeo | — |
