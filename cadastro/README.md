# Citizen Assist AI — Gerenciador de Serviços ao Cidadão

**Global Solution 2026.2 — Data Structures and Algorithms (DSA)**
Linguagem: **Python 3.8+** (sem bibliotecas externas)

Integrantes:
- Leonardo Takachi — RM: ______
- __________________ — RM: ______

---

## 1. Objetivo

Protótipo de terminal que centraliza registros **fictícios** de serviços e orientações de interesse público (documentos, assistência social, educação, saúde e atendimento comunitário) e permite cadastrar, consultar, listar, atualizar, excluir, pesquisar e ordenar esses registros por um menu interativo.

Todos os registros ficam numa **lista simplesmente encadeada implementada pela equipe**. A lista nativa do Python (`[]`) não é usada como armazenamento. A busca e a ordenação (Merge Sort) também foram implementadas à mão, sem `sorted()` nem `list.sort()`.

## 2. Campos dos registros (classe `Servico`)

| Campo | Tipo | Obrigatório | Validação |
|---|---|---|---|
| `id` | int | Sim | Inteiro ≥ 1 e **único** na lista |
| `titulo` | str | Sim | Não pode ser vazio; máximo de 200 caracteres |
| `categoria` | str | Sim | Escolhida por número entre: Documentos, Assistência Social, Educação, Saúde, Atendimento Comunitário, Outros |
| `descricao` | str | Sim | Não pode ser vazio; máximo de 200 caracteres |
| `publico_alvo` | str | Sim | Não pode ser vazio; máximo de 200 caracteres |
| `canal` | str | Sim | Canal ou local de atendimento; não pode ser vazio |
| `horario` | str | Não | Campo extra opcional |

## 3. A lista encadeada

```
 cabeca                                       cauda
   │                                            │
   ▼                                            ▼
 ┌──────────┬───┐   ┌──────────┬───┐   ┌──────────┬──────┐
 │ Servico  │ ●─┼──►│ Servico  │ ●─┼──►│ Servico  │ None │
 └──────────┴───┘   └──────────┴───┘   └──────────┴──────┘
     No                  No                  No
```

- **`No`**: guarda `dado` (um objeto `Servico`) e `proximo` (referência para o próximo nó, ou `None`).
- **`ListaEncadeada`**: guarda `cabeca` (primeiro nó), `cauda` (último nó) e `tamanho`.

| Operação | Método | Como funciona |
|---|---|---|
| Inserção | `inserir_no_fim(servico)` | Verifica se o ID já existe; se não existir, liga o novo nó depois da `cauda`. |
| Percurso | `__iter__()` | Anda de `cabeca` até `None` seguindo `proximo`. |
| Busca | `buscar_por_id(id)` | Busca linear nó a nó. |
| Atualização | `atualizar(id, **campos)` | Localiza o nó e altera os campos; o ID não pode ser trocado. |
| Remoção | `remover(id)` | Guarda o nó `anterior` durante o percurso e religa `anterior.proximo = atual.proximo`. Trata a remoção da cabeça, do meio e da cauda, atualizando `cabeca` e `cauda` quando necessário. |
| Liberação | `limpar()` | Desfaz todos os encadeamentos ao encerrar o programa. |

> Em Python a memória é liberada pelo coletor de lixo quando não há mais referências ao nó. Por isso, na remoção o nó é desligado (`atual.proximo = None`) e deixa de ser referenciado pela lista.

## 4. Organização do código

```
citizen_assist_ai/
├── main.py              # menu interativo, leitura e validação de entradas
├── servico.py           # classe Servico + lista de categorias
├── lista_encadeada.py   # classes No e ListaEncadeada (CRUD)
├── algoritmos.py        # pesquisa linear por atributo + Merge Sort
├── dados_exemplo.py     # 8 serviços fictícios para demonstração
├── tests/
│   ├── test_lista.py        # 17 testes automatizados (unittest)
│   └── gerar_evidencias.py  # roda o menu com roteiros e salva as saídas
└── docs/
    ├── ALGORITMOS_E_BIG_O.md   # algoritmos de busca/ordenação e análise Big-O
    ├── TESTES.md               # tabela entrada / esperado / observado
    └── evidencias/             # saídas do terminal de cada cenário
```

## 5. Como executar

Requisito: Python 3.8 ou superior. Não é preciso instalar nenhuma biblioteca.

```bash
# dentro da pasta citizen_assist_ai
python main.py            # Windows
python3 main.py           # Linux / macOS
```

Testes:

```bash
python -m unittest -v tests/test_lista.py    # testes automatizados
python tests/gerar_evidencias.py             # regenera docs/evidencias/
```

## 6. Como usar

```
  1 - Cadastrar serviço
  2 - Consultar serviço por ID
  3 - Listar todos os serviços
  4 - Atualizar serviço
  5 - Excluir serviço
  6 - Pesquisar (título, categoria ou público-alvo)
  7 - Ordenar (ID, título ou categoria)
  8 - Carregar dados de exemplo
  0 - Sair
```

- O sistema **começa vazio**. Use a opção **8** para carregar 8 serviços fictícios, ou cadastre os seus com a opção **1**.
- **Cadastrar:** informe o ID e os campos. A categoria é escolhida pelo número. Se algum valor for inválido, o sistema mostra o erro e pede de novo.
- **Atualizar:** mostra os dados atuais. Digite o novo valor ou aperte **Enter** para manter o atual.
- **Excluir:** mostra o registro e pede confirmação (S/N).
- **Pesquisar:** encontra registros que **contêm** o termo, sem diferenciar maiúsculas de minúsculas nem acentos. Exemplo: `saude` encontra "Saúde".
- **Ordenar:** reorganiza a própria lista encadeada pelo critério e sentido escolhidos.

### Tratamento de entradas inválidas

| Situação | Mensagem |
|---|---|
| Opção de menu inexistente (`15`, `-1`) | `[ERRO] Opção 15 não existe...` |
| Texto onde se espera número (`abc`, `2.5`) | `[ERRO] 'abc' não é um número inteiro válido.` |
| Campo obrigatório vazio | `[ERRO] Campo obrigatório. Não pode ficar vazio.` |
| ID ≤ 0 ou categoria fora da faixa | `[ERRO] O valor deve ser maior ou igual a 1.` |
| ID duplicado | `[ERRO] Já existe um serviço com o ID 105...` |
| Registro não encontrado | `[AVISO] Serviço com ID 999 não encontrado.` |
| Operação em lista vazia | `[AVISO] Nenhum serviço cadastrado. A lista está vazia.` |
| Ctrl+C / Ctrl+D | Encerra com segurança e libera a lista |

## 7. Documentação complementar

- [Algoritmos de busca e ordenação + análise Big-O](docs/ALGORITMOS_E_BIG_O.md)
- [Testes e evidências](docs/TESTES.md)
