# Testes e Evidências

Os testes foram feitos em duas frentes:

1. **Testes automatizados** (`tests/test_lista.py`): 17 testes com `unittest` sobre a lista encadeada, a pesquisa e a ordenação. Resultado: **17/17 OK**. A saída completa está em [`evidencias/CT00_testes_automatizados.txt`](evidencias/CT00_testes_automatizados.txt).
2. **Testes funcionais pelo menu** (CT01 a CT11): o script `tests/gerar_evidencias.py` executa o programa real com roteiros de entrada e salva a saída do terminal em `docs/evidencias/`. Nos arquivos, o valor digitado aparece logo após cada pergunta.

Para reproduzir: `python tests/gerar_evidencias.py`

Dados usados: 8 serviços fictícios da opção 8 (IDs 101, 102, 103, 104, 105, 107, 108, 110), carregados nesta ordem: 105, 101, 110, 103, 108, 102, 107, 104.

---

## Tabela de cenários

| CT | Funcionalidade | Entrada | Resultado esperado | Resultado observado | Status |
|---|---|---|---|---|---|
| 01 | **Lista vazia** | Sem cadastrar nada: listar (3), consultar (2), excluir (5), atualizar (4), pesquisar (6), ordenar (7) | Aviso de lista vazia em todas as operações, sem erro | 6× `[AVISO] Nenhum serviço cadastrado. A lista está vazia.` | ✅ |
| 02 | Cadastro válido | ID `1`, "Emissão de CPF", categoria `1`, demais campos preenchidos; depois consultar ID `1` | `[OK] Serviço 1 cadastrado`; consulta mostra todos os campos | `[OK] Serviço 1 cadastrado com sucesso.` e ficha completa com Categoria = Documentos | ✅ |
| 03 | Entradas inválidas no cadastro | ID `abc`, `-5`, vazio, depois `20`; título vazio; categoria `9`, `x`, depois `4`; descrição, público e canal vazios | Erro em cada valor inválido e nova pergunta; cadastro concluído no final | `'abc' não é um número inteiro válido`, `deve ser maior ou igual a 1`, `Valor obrigatório`, `menor ou igual a 6`, 4× `Campo obrigatório`. Depois, `[OK] Serviço 20 cadastrado` e Total: 1 | ✅ |
| 04 | **ID duplicado** | Carregar exemplos; cadastrar ID `105` (já existe), depois `200`; carregar exemplos de novo | Rejeitar 105 e aceitar 200; recarga não duplica | `[ERRO] Já existe um serviço com o ID 105.`, `[OK] Serviço 200 cadastrado`, `0 carregado(s). 8 ignorado(s) por ID já existente.` e Total: 9 | ✅ |
| 05 | Listagem com múltiplos registros | Carregar exemplos (8) e listar (3) | Tabela com 8 registros na ordem de inserção | 8 linhas (105, 101, 110, 103, 108, 102, 107, 104) e Total: 8 | ✅ |
| 06 | Consulta por ID | `103`; `999`; `dez` e depois `110` | Ficha do 103; aviso de não encontrado; erro de número inválido e ficha do 110 | Ficha "Vacinação de rotina"; `[AVISO] Serviço com ID 999 não encontrado.`; `'dez' não é um número inteiro válido` e ficha "Matrícula na rede pública" | ✅ |
| 07 | Atualização | ID `101`: novo título e canal, Enter nos demais; ID `999`; ID `102` com Enter em tudo; consultar `101` | Só os 2 campos alterados mudam; 999 não encontrado; aviso de nada alterado | `[OK] Serviço 101 atualizado (2 campo(s) alterado(s)).` e consulta mostra o novo título/canal com a categoria mantida; `ID 999 não encontrado`; `[AVISO] Nenhum campo alterado.` | ✅ |
| 08 | **Exclusão** | Excluir `105` (**cabeça**), `103` (**meio**, responder "talvez" e depois "s"), `104` (**cauda**), `110` com "n", `999`; listar | Remove cabeça, meio e cauda religando a lista; cancelamento e ID inexistente não alteram | Restam 7, 6 e 5; `Responda com S ou N`; `Exclusão cancelada`; `ID 999 não encontrado`; lista final: 101, 110, 108, 102, 107 (Total: 5) | ✅ |
| 09 | **Pesquisa** | Categoria `saude`; título `CARTEIRA`; público `idosos`; título `passaporte`; atributo `5` (inválido), termo vazio e depois `rg` | Ignora maiúsculas/acentos; aviso quando não há resultado; valida as entradas | 2 resultados (103, 104); 1 (102); 1 (107); `[AVISO] Nenhum serviço encontrado...`; `menor ou igual a 3`, `Campo obrigatório` e 1 resultado (105) | ✅ |
| 10 | **Ordenação** | Título crescente; ID decrescente; categoria crescente | Lista reordenada corretamente | Título: 104, 107, 101, 102, 105, 110, 108, 103 ✔ ID desc: 110 → 101 ✔ Categoria: Assistência Social, Atendimento Comunitário, Documentos, Educação, Saúde ✔ | ✅ |
| 11 | Menu inválido | `abc`, `15`, `-1`, vazio, `2.5`, `0` | Mensagem de erro e volta ao menu; `0` encerra | `Opção inválida: 'abc'`, `Opção 15 não existe`, `Opção -1 não existe`, `Opção inválida: ''`, `Opção inválida: '2.5'` e depois `Recursos liberados. Até logo!` | ✅ |

---

## Trechos das evidências

### CT01: operações em lista vazia
```
Escolha uma opção: 3

== LISTA DE SERVIÇOS ==
  [AVISO] Nenhum serviço cadastrado. A lista está vazia.
...
Escolha uma opção: 5

== EXCLUIR SERVIÇO ==
  [AVISO] Nenhum serviço cadastrado. A lista está vazia.
```

### CT04: ID duplicado
```
== CADASTRAR SERVIÇO ==
  ID (inteiro positivo): 105
  [ERRO] Já existe um serviço com o ID 105. Informe outro ID.
  ID (inteiro positivo): 200
```

### CT08: exclusão da cabeça, do meio e da cauda
```
Antes:  105 → 101 → 110 → 103 → 108 → 102 → 107 → 104
  [OK] Serviço 105 excluído. Restam 7 registro(s).   (cabeça)
  Confirma a exclusão? (S/N): talvez
  [ERRO] Responda com S ou N.
  Confirma a exclusão? (S/N): s
  [OK] Serviço 103 excluído. Restam 6 registro(s).   (meio)
  [OK] Serviço 104 excluído. Restam 5 registro(s).   (cauda)
  Confirma a exclusão? (S/N): n
  [AVISO] Exclusão cancelada.
Depois: 101 → 110 → 108 → 102 → 107
```

### CT10: ordenação por título (Merge Sort)
```
  [OK] Lista ordenada por Título (crescente) com Merge Sort.
    ID | Título                                 | Categoria
  ----------------------------------------------------------------
   104 | Atendimento odontológico               | Saúde
   107 | Benefício de Prestação Continuada      | Assistência Social
   101 | Cadastro Único (CadÚnico)              | Assistência Social
   102 | Carteira de Trabalho Digital           | Documentos
   105 | Emissão de RG                          | Documentos
   110 | Matrícula na rede pública              | Educação
   108 | Mutirão de limpeza do bairro           | Atendimento Comunitário
   103 | Vacinação de rotina                    | Saúde
  ----------------------------------------------------------------
  Total: 8 registro(s)
```

As saídas completas de cada cenário estão em [`evidencias/`](evidencias/).

---

## Testes automatizados (resumo)

| Grupo | O que verifica |
|---|---|
| `TestListaVazia` | Estado inicial; busca, remoção, atualização, pesquisa e ordenação com a lista vazia |
| `TestInsercaoEBusca` | Ordem de inserção, cabeça/cauda corretas, rejeição de ID duplicado, busca existente e inexistente |
| `TestAtualizacao` | Altera os campos sem permitir trocar o ID |
| `TestRemocao` | Remoção da cabeça, do meio e da cauda (com inserção depois), de todos os nós e de um ID inexistente |
| `TestPesquisa` | Ignora maiúsculas e acentos, vários resultados, nenhum resultado, lista original intacta |
| `TestOrdenacao` | Por ID, por título decrescente, cauda correta depois de ordenar, estabilidade em empates, lista com 1 elemento |
