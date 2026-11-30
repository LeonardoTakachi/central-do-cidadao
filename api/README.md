# api/ — API única da Central (Fase 1)

FastAPI que liga o totem e o painel aos 8 módulos. A API não tem regra de negócio própria: cada rota chama funções que já existem nas pastas dos trabalhos.

```bash
cd api
pip install -r ../requirements.txt
uvicorn main:app --reload        # http://127.0.0.1:8000/docs para testar tudo pelo navegador
python -m pytest tests -q        # 26 testes, sem subir servidor
```

## Rotas

| Método e rota | Módulo | O que faz |
|---|---|---|
| `GET /` | — | Saúde da API e lista de rotas |
| `POST /perguntar` | agente | Pergunta em texto livre ao agente de IA; devolve resposta, fichas citadas e modo (llm, offline ou regras) |
| `POST /buscar` | busca | Busca por pontuação nas orientações ao consumidor: melhor resposta, confiança e até 2 alternativas |
| `GET /buscar/categorias` · `/buscar/categorias/{nome}` · `/buscar/orientacoes/{id}` | busca | Navegação por menu |
| `GET /servicos` | cadastro | Lista com pesquisa (`campo` + `termo`) e ordenação por Merge Sort (`ordenar_por`, `crescente`) |
| `GET /servicos/{id}` · `POST /servicos` · `PUT /servicos/{id}` · `DELETE /servicos/{id}` | cadastro | CRUD sobre a lista encadeada |
| `GET /servicos/categorias` | cadastro | Categorias aceitas |
| `GET /servicos/exportar` | cadastro | Catálogo completo em JSON, na ordem do cadastro (igual a `dados/catalogo_servicos.json`) |
| `GET /regras/voto?idade=17&alfabetizado=true` | regras | Voto obrigatório, facultativo ou ainda não pode |
| `GET /regras/voto/tabela-verdade` | regras | As 16 combinações de A, B, C e D |
| `POST /energia/simular` | energia | Gasto do banho por mês e economia com 5 minutos ou aquecedor solar |
| `POST /energia/conversar` | energia | Conversa com o assistente de energia (o estado volta na resposta) |
| `GET /frota` · `GET /frota/diagnostico` | frota | Frota atual, necessária e proposta; postos e propriedades da matriz |
| `GET /vagas` · `POST /vagas` | iot | Último estado dos sensores; a ponte da Pico envia `{"ocupadas": [false, true, false]}` |
| `GET /indicadores` · `GET /indicadores/modelos` | indicadores | Números do painel e resumo das regressões (base simulada por enquanto) |

## Decisões

- **Privacidade em toda entrada de texto.** `privacidade.py` reaproveita as expressões regulares do agente e troca CPF, RG, e-mail, telefone, CEP, endereço e números longos por `[TIPO OCULTO]` antes de qualquer módulo ver o texto. A resposta informa o que foi removido em `dados_removidos`, nunca o valor. A `/buscar` mantém a regra do trabalho original: pergunta com `@` ou 8+ dígitos é recusada.
- **Erros não ecoam a entrada.** O erro 422 lista só o campo e o problema, porque o valor enviado pode conter dado pessoal. Um erro inesperado devolve uma mensagem simples, sem traceback.
- **Quase nada é gravado.** Cadastro e vagas ficam em memória: reiniciar a API volta aos 8 serviços de exemplo e a "sem dados" nas vagas. A exceção é o catálogo: toda alteração no cadastro grava `dados/catalogo_servicos.json` (gravação atômica, dentro da trava), gerado a partir da lista encadeada. O arquivo entra no git; ele ainda não é lido na inicialização. O banco (SQLite) entra junto com o registro de atendimentos.
- **Texto vai no corpo (POST), nunca na URL**, para não aparecer em log de servidor. Só a idade vai na URL de `/regras/voto`.
- **Trava no cadastro.** Duas requisições ao mesmo tempo poderiam religar os nós da lista encadeada juntas; um `threading.Lock` evita isso.
- **Token opcional nas vagas.** Com a variável `VAGAS_TOKEN` definida, o `POST /vagas` exige o cabeçalho `X-Token`, para ninguém de fora mudar o status do estacionamento.
- **Agente com ou sem IA.** Com `GROQ_API_KEY` definida, `/perguntar` usa o Groq; sem ela, o modo offline.
