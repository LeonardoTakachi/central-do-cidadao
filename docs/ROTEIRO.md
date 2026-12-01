# Roteiro: do estado atual até o final

## Estado em 01/12/2026 (fim do dia)

| Fase | Situação |
|---|---|
| 0, 1 e 2 | **Concluídas.** Fase 2: juiz na rodada 5 com originais 23/26 e novas 11/13 (meta 23/26 e 10/13). |
| Rodada 6 do juiz | **Pendente (pausada).** Depois da rodada 5 entraram as correções do #9, #13 e #33 e o juiz v4; falta medir. |
| 3. Totem e painel | **Código pronto** (totem, painel, `/atendimentos`, base real nos indicadores, `.env` carregado pela API). Pendente só o teste com uma pessoa de fora ("Feito quando"). |
| 4. IoT ao vivo | **Não iniciada.** |
| 5. Testes com usuários, dados e vídeo | Não iniciada. |

Testes: 510 passando em `python rodar_testes.py` (10 pastas).

**Para retomar a rodada 6** (gasta a cota do Groq; não rodar junto com um teste do totem com IA). Na pasta `agente/`, com a `GROQ_API_KEY` no ambiente (o `pre_teste.py` e o `juiz.py` não leem o `.env` sozinhos):

```bash
cd agente
set -a && . ../.env && set +a        # Git Bash: carrega a chave do .env só neste terminal
python pre_teste.py 2                # código 2 = cota acabou: esperar e rodar de novo
python juiz.py                       # juiz v4; se parar na cota: python juiz.py --continuar
```

Depois: comparar com a rodada 5, registrar no `agente/README.md` e commitar `agente/resultados/`.

---

Este roteiro cobre as **pendências imediatas** e as **Fases 2 a 5**. Cada fase termina com algo que roda e pode ser mostrado. Marque `[x]` ao concluir cada tarefa e confira o critério "Feito quando" antes de passar para a próxima fase.

Arquitetura alvo:

```
Totem (Streamlit) ─┐                 ┌─ agente/      (IA, fichas Aurora)
                   ├─> API FastAPI ──┼─ busca/       (consumidor)
Painel (Streamlit) ┘   (api/)        ├─ cadastro/    (lista encadeada)
                         ▲           ├─ regras/      (voto)
Pico (Wokwi) ─ ponte ────┘           ├─ energia/     (banho)
                                     ├─ frota/       (ônibus)
                                     ├─ iot/logica   (vagas)
                                     └─ indicadores/ (estatística) ── SQLite (atendimentos anônimos)
```

---

## Pendências imediatas (fazer primeiro)

- [x] Se `api/` não estiver no GitHub, commitar a Fase 1 e dar push.
- [x] Testar o `POST /perguntar` **com** `GROQ_API_KEY` definida: perguntas 1, 3, 10, 22 e 25 do `agente/golden.csv`. Conferir que vem `"modo": "llm"`, que cita a ficha e que não repete o CPF. → 5/5 com modo llm, ficha citada e CPF oculto (30/11/2026). Achou o falso positivo da regex NUMERO, já corrigido.
- [x] Rodar `python agente/juiz.py` uma vez com a chave e guardar `agente/resultados/julgamento.csv`. Referência do notebook: 23/26 (88%) na versão v3. Se ficar abaixo, investigar antes de seguir. → 21/26 → 22/26 → **23/26** em 3 rodadas (30/11/2026). Detalhes por pergunta em `agente/README.md`.
- [ ] Abrir o `iot/diagram.json` no Wokwi (projeto "Raspberry Pi Pico (MicroPython)", com `main.py` e `logica.py`) e conferir ligações e funcionamento. O arquivo foi gerado por script e nunca foi aberto. Corrigir o que for preciso.
- [x] Perguntar ao Leonardo as decisões em aberto, que mudam as fases seguintes:
  1. O Giovane vai participar? (divisão de tarefas por fase) → **Não. Leonardo faz tudo; sem divisão por pessoa.**
  2. Objetivo final: portfólio, Challenge/Next da FIAP ou aprendizado? (quanto investir em visual e deploy) → **Portfólio. Caprichar no visual e no README; o deploy (Fase 5) deixa de ser opcional.**
  3. Groq na nuvem ou Ollama local? → **Groq na nuvem** (como hoje).
  4. Manter as fichas fictícias de Aurora ou trocar por regras reais de uma cidade? → **Manter Aurora.**
  5. Totem físico (tela + Pico de verdade) ou só simulado? → **Só simulado** (Wokwi e `simular_vagas.py`; a tarefa da Pico W real fica fora).

  _Decisões respondidas em 30/11/2026._

---

## Fase 2 — Agente com ferramentas

Objetivo: uma pergunta no totem chega ao agente, e ele usa o módulo certo (fichas, consumidor, energia, vagas, voto, serviços, transporte), sem perder as proteções que o trabalho de Prompt & AI já tinha.

- [x] **Exportar o cadastro (pendente da Fase 1).** `GET /servicos/exportar` devolve o catálogo em JSON. Toda alteração no cadastro grava `dados/catalogo_servicos.json` (o JSON entra no git; o arquivo é gerado a partir da lista encadeada, sem mudar `cadastro/`).
- [x] **Roteador sem IA.** Novo nó `rotear` no grafo do agente, depois de `proteger`. Por palavras-chave decide o domínio: `documentos` (fichas Aurora, fluxo atual), `consumidor` (busca do PCP), `energia`, `vagas`, `voto`, `servicos`, `transporte`, `fora_do_escopo`. Precisa funcionar no modo offline, sem LLM. Escrever os termos de cada domínio num dicionário explicável, como no `base.py`. → `agente/roteador.py`: vence o termo mais específico (mais palavras); empate vira pergunta ao usuário, sem LLM; injection não é desempatada. O #9 do golden vai para `voto`: a tool de voto precisa continuar citando a FC-03.
- [x] **Ferramentas (tools).** Funções Python que chamam os módulos direto, sem HTTP: `consultar_vagas()`, `situacao_voto(idade, alfabetizado)`, `simular_energia(minutos, pessoas)`, `buscar_consumidor(pergunta)`, `listar_servicos(termo)` e `resumo_frota()`. Com LLM: registrar como tools do LangGraph (`bind_tools` + `ToolNode`), e o LLM escolhe e preenche os argumentos. Sem LLM: o roteador chama a tool e uma função de formatação monta a resposta. → Feito em `ferramentas.py` (6 tools), `formatar.py` (sem IA) e `ferramenta_llm.py` (com IA). Decisão: o roteador escolhe o domínio e o LLM recebe só a ferramenta dele, no máximo 1 chamada; a ferramenta é executada pelo código (não por `ToolNode`) para validar os argumentos antes; fonte, regra geral do voto e itens da FC-03 entram no rodapé por código. Voto: um só critério de idade (Constituição).
- [x] **Dados que a tool não pode receber.** A `situacao_voto` recebe só idade e alfabetização. Se o texto tiver data de nascimento, CPF etc., o filtro já ocultou e o agente pede só a idade. → O proteger passou a ocultar a data de nascimento (só perto de "nasci"/"nascimento"). O LLM que calcula a idade pela data cai no plano B.
- [x] **Origem em toda resposta.** Campo `origem` no retorno de `responder()`: `"fichas Aurora (fictício)"`, `"gov.br/Procon (real)"`, `"sensores"`, `"simulação"` etc. A API repassa o campo.
- [x] **Plano B.** LLM falhou (cota, rede, modelo aposentado) → tool + formatação sem IA, ou busca do PCP. O usuário nunca vê erro técnico.
- [x] **Auditor por código (vindo do juiz de 30/11/2026).** → `agente/auditor.py`, nó `auditar` entre `gerar` e `revisar`; genérico (lê a linha da ficha usada), testado só com perguntas fora do golden. Depois do `gerar`, conferir contra a ficha e completar ou cair no offline, sem mais regras no prompt: passos que a ficha não traz (#19), valor sem o prazo da mesma linha (#13), exceção cortada (#3, "roubo ou furto") e horário omitido (#18). Usar `pre_teste.py` e `termos_obrigatorios.csv` para medir (incluir "sem agendamento" no #7).
- [x] **Checagem de polaridade por código** no nó `revisar`: se a ficha diz "não" e a resposta começa com "Sim" (ou o contrário), corrigir ou cair no modo offline. Era uma melhoria anotada no trabalho.
- [x] **Golden dataset ampliado.** Manter as 26 mensagens originais e acrescentar pelo menos 12 novas, 2 por domínio novo: energia, vagas, voto, consumidor, serviços e transporte. Incluir 1 injection e 1 dado pessoal entre as novas. Atualizar `juiz.py` para os novos tipos.
- [x] **Testes.** Roteamento das 38+ mensagens no modo offline, cada tool com entradas válidas e inválidas, e a API repassando `origem`. → `test_roteador.py` (39 do golden), `test_ferramentas.py`, `test_formatar.py`, `test_ferramenta_llm.py` e, na API, `origem` de todos os domínios e o "Feito quando" nos dois modos.

**Feito quando:** "tem vaga PCD?", "meu voto é obrigatório com 17 anos?", "banho de 10 minutos, somos 3" e "caí num golpe do Pix" são respondidas pelo `/perguntar` com a tool certa, nos dois modos. O juiz, com chave, mantém pelo menos 23/26 nas originais.

**Situação (01/12/2026):** feito. As 4 perguntas passam pelo `/perguntar` com a tool certa nos dois modos (`api/tests/test_api.py::test_feito_quando_fase2`). Juiz, rodada 5: originais 23/26 e novas 11/13 (meta da rodada: 23/26 e 10/13). Depois da rodada 5 entraram 3 correções (#9, #13, #33) e o juiz v4 (#28); a rodada 6 que mede tudo isso está pendente (ver "Estado" no topo). Detalhes em `agente/README.md`.

---

## Fase 3 — Totem e painel (Streamlit)

Objetivo: as duas telas da demo funcionando de verdade, consumindo só a API. Usar a demo visual como referência de layout e cores: https://claude.ai/artifact/VEnRHUM6wLtGH1aPmqHRHp

- [x] **Registro de atendimentos anônimos.** `POST /atendimentos` com `{tema, tempo_s, tentativas, resolveu, confianca, nota}` e validação de faixas. Grava em SQLite (`dados/central.sqlite3`, que fica no `.gitignore`). Sem texto de mensagem, sem IP, sem identificador de pessoa; data só no formato AAAA-MM-DD. `GET /atendimentos/exportar.csv` para o painel e para a Fase 5.
- [x] **`web/totem.py`.** URL da API em `API_URL` (padrão `http://127.0.0.1:8000`), chamadas com `httpx`. Telas:
  - **Documentos:** chat com `/perguntar`, mostrando ficha, origem e aviso.
  - **Consumidor:** `/buscar` e menu por categoria.
  - **Vagas:** `/vagas`, atualizando sozinha a cada 3 s com `st.fragment(run_every=3)`.
  - **Energia:** `/energia/simular` com botões + e −.
  - **Transporte:** `/frota`.
  - **Meu voto:** `/regras/voto`.
  - No fim de cada atendimento, nota de 1 a 5 → `POST /atendimentos`. O tempo é medido no totem, entre a primeira pergunta e a nota.
- [x] **Carregar o catálogo ao iniciar a API.** Se `dados/catalogo_servicos.json` existir, a API carrega os serviços dele na `ListaEncadeada`; senão, os 8 exemplos.
- [x] **`web/painel.py`.** Cadastro de serviços (tabela + formulário de criar, editar e excluir no `/servicos`); indicadores (`/indicadores`, mostrando se a base é simulada ou real); frota hoje × necessária (gráfico de barras); tabela de energia; vagas ao vivo. Na primeira linha, um aviso de que é protótipo.
- [x] **`/indicadores` com base real.** Com 30 atendimentos ou mais no SQLite, usar a base real (`"base": "real"`); com menos, continuar na simulada e dizer isso.
- [x] **Acessibilidade.** Fonte de 18 px ou mais no totem, contraste de pelo menos 4,5:1, tudo usável só com teclado, botões grandes (44 px ou mais) e frases curtas.
- [x] **Testes.** `/atendimentos` (validação, nada de texto livre guardado) e telas com `streamlit.testing.v1.AppTest` (abrem sem erro, com a API simulada por `monkeypatch`).
- [x] README com "como rodar": API num terminal, `streamlit run web/totem.py` em outro.

**Feito quando:** uma pessoa de fora usa o totem sem ajuda, tira uma dúvida em cada tela e dá a nota, e o atendimento aparece no painel.

**Situação (01/12/2026):** telas, rotas e testes prontos (totem com 6 telas, painel com 4 abas, `/atendimentos`, `/indicadores` com base real e `/indicadores/agente`; 29 testes com `AppTest`). Depois: Groq com tempo limite de 20 s e totem esperando até 90 s no chat ("Pensando..."), e a API carregando o `.env` ao iniciar. O fluxo nota → painel está testado de ponta a ponta. Falta o teste com uma pessoa de fora, que é do Leonardo. Capturas em `docs/telas/`.

---

## Fase 4 — IoT ao vivo (não iniciada)

Objetivo: mexer num sensor no Wokwi muda o totem em poucos segundos.

- [ ] **Ponte da Serial: `iot/ponte_serial.py`.** Lê as linhas `STATUS {...}` que a Pico imprime, converte `vagas` (1 = livre) em `ocupadas` (true = ocupada) e envia `POST /vagas` com o cabeçalho `X-Token` (variável `VAGAS_TOKEN`). Caminho recomendado: extensão **Wokwi for VS Code** com `rfc2217ServerPort = 4000` no `wokwi.toml` e `serial.serial_for_url("rfc2217://localhost:4000")` (pyserial). Reconectar sozinho se a simulação reiniciar. Criar `iot/wokwi.toml` e documentar.
- [ ] **Simulador sem Wokwi: `iot/simular_vagas.py`.** Manda leituras aleatórias ou um roteiro fixo (todas livres → ocupa uma por uma → lota → libera) para o `/vagas`. Serve para a demo e para testes sem hardware.
- [ ] **Ligar o token:** `VAGAS_TOKEN` no `.env` da API e da ponte.
- [ ] **Testes:** o parser da linha `STATUS` (linha válida, quebrada, JSON inválido, outra saída qualquer da Pico) e a conversão vagas → ocupadas.
- [ ] Opcional, se o Leonardo quiser hardware de verdade: Pico W com `urequests` mandando direto para a API (precisa de URL pública).

**Feito quando:** ocupar a vaga PCD no Wokwi (ou no simulador) faz o totem mostrar "Vaga PCD ocupada" em até 5 s, e lotar mostra "LOTADO!".

---

## Fase 5 — Testes com usuários, dados e apresentação

- [ ] **Teste com 5 pessoas ou mais, de fora do grupo.** 3 tarefas (ex.: documentos da 2ª via do RG por perda; quanto custa o banho da casa; tem vaga PCD?) e questionário de 5 perguntas (escala de 1 a 5), com pelo menos 1 frase negativa para reduzir o viés de concordância (limitação apontada no trabalho de PAI). Registrar só tempo, acerto e notas. Criar `docs/testes_usuarios/` com roteiro, ficha de registro e resultados, no mesmo modelo de `energia/testes_usuarios/`.
- [ ] **Indicadores reais.** Exportar os atendimentos do SQLite e rodar `indicadores/analise.py` na base real. Atualizar `indicadores/README.md` com os resultados e as interpretações. A base simulada continua no repositório só para testes.
- [ ] **Melhorias a partir do teste.** Pelo menos 2 ajustes concretos, com antes e depois registrados.
- [ ] **README final.** Diagrama da arquitetura, prints ou GIF do totem e do painel, como rodar, resultados (juiz, testes com usuários, indicadores), limitações e créditos por disciplina.
- [ ] **Vídeo de demonstração** (3 a 5 min, narração humana): jornada do cidadão (chega, vê a vaga, pergunta do RG, voto, energia, nota) e painel do gestor.
- [ ] **Opcional: deploy.** API no Render ou Railway e telas no Streamlit Community Cloud, com as chaves em secrets e `VAGAS_TOKEN` obrigatório em produção.

**Feito quando:** existe um vídeo mostrando a jornada inteira, e o README tem os resultados reais.

---

## Lembretes técnicos

- Pastas novas previstas: `web/` (Streamlit) e `dados/` (catálogo JSON; o SQLite fica ignorado). Acrescentar `streamlit`, `pyserial` e o que mais entrar ao `requirements.txt`.
- Os nomes de arquivos novos não podem colidir com os que a API importa (`agente`, `base`, `protecoes`, `assistente`, `base_conhecimento`, `orientacao`, `servico`, `lista_encadeada`, `algoritmos`, `dados_exemplo`, `voto`, `frota`, `logica`, `analise`, `gerar_dados_simulados`, `calculadora_energia`, `assistente_energia`).
- Cadastro e vagas ficam em memória na API. Se for preciso persistir o cadastro, salvar e carregar `dados/catalogo_servicos.json` na inicialização, sempre usando a `ListaEncadeada`.
- Mantenha cada pasta rodando sozinha, como na entrega original.
