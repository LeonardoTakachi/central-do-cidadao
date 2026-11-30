# Algoritmos de Busca e Ordenação e Análise Big-O

## Hipóteses adotadas

- **n** é o número de nós (registros) da lista encadeada no momento da operação.
- A lista é **simplesmente encadeada**: cada nó só conhece o próximo. Não há acesso por índice, então chegar ao k-ésimo nó exige percorrer k nós.
- A lista mantém referências para a **cabeça** e para a **cauda**, além de um contador `tamanho`.
- Os textos têm no máximo 200 caracteres, porque a entrada é validada. Por isso comparar ou normalizar dois textos custa um valor **constante**, O(1), em relação a n.
- Criar um nó, ler ou alterar um atributo e religar uma referência custam O(1).

---

## 1. Busca

### 1.1 Busca linear por ID — `ListaEncadeada.buscar_por_id`

**Funcionamento:** começa na cabeça e compara o `id` de cada nó com o procurado, avançando por `proximo`. Retorna o registro quando encontra, ou `None` ao chegar no fim.

```python
atual = self.cabeca
while atual is not None:
    if atual.dado.id == id_servico:
        return atual.dado
    atual = atual.proximo
return None
```

**Por que linear e não binária?** A busca binária precisa de acesso direto ao elemento do meio. Numa lista encadeada, chegar ao meio já custa O(n/2), então a busca binária não traz ganho. Além disso, a lista nem sempre está ordenada por ID.

| Caso | Situação | Custo |
|---|---|---|
| Melhor | O ID está na cabeça | **O(1)** |
| Médio | O ID está em uma posição aleatória (~n/2 comparações) | **O(n)** |
| Pior | O ID está na cauda ou não existe (n comparações) | **O(n)** |

### 1.2 Pesquisa por atributo — `algoritmos.pesquisar`

**Funcionamento:** percorre **todos** os nós e verifica se o atributo escolhido (título, categoria ou público-alvo) **contém** o termo digitado. A comparação ignora maiúsculas e acentos: os dois textos passam por `normalizar()`, que remove acentos e aplica `casefold()`. Cada registro encontrado é anexado pela cauda em uma **nova ListaEncadeada** de resultados, em O(1) por anexação. A lista original não é alterada.

- **Custo: Θ(n) em todos os casos.** Como pode haver vários resultados, não dá para parar no primeiro, então a lista é sempre percorrida inteira.
- Considerando o tamanho m dos textos, o custo seria O(n·m). Pela hipótese dos textos limitados, isso vira O(n).
- **Espaço extra:** O(r) nós na lista de resultados, sendo r a quantidade de registros encontrados. Os nós apontam para os **mesmos** objetos `Servico`, sem copiar os dados.

---

## 2. Ordenação: Merge Sort em lista encadeada — `algoritmos.ordenar`

### Por que Merge Sort?

| Algoritmo | Custo numa lista encadeada | Observação |
|---|---|---|
| Bubble / Insertion / Selection | O(n²) | Simples, mas lento para listas grandes |
| Quick Sort | O(n log n) médio, **O(n²) no pior caso** | Depende da escolha do pivô; a lista não tem acesso aleatório |
| **Merge Sort** | **O(n log n) sempre** | Só precisa de acesso sequencial, o que combina com a lista encadeada. Não precisa de vetor auxiliar: apenas religa os nós. É **estável**. |

### Funcionamento (dividir e conquistar)

1. **Caso base:** uma lista com 0 ou 1 nó já está ordenada.
2. **Dividir** (`_dividir`): encontra o meio com a técnica do **ponteiro lento e ponteiro rápido**. O rápido anda 2 nós enquanto o lento anda 1. Quando o rápido chega ao fim, o lento está no meio. A lista é cortada ali com `lento.proximo = None`.
3. **Conquistar:** ordena recursivamente cada metade.
4. **Intercalar** (`_intercalar`): compara as cabeças das duas metades e liga o menor nó ao final da lista resultado, repetindo até uma das metades acabar. O que sobrar é ligado direto. Um **nó sentinela** evita tratar o primeiro elemento como caso especial.
5. Ao final, a função percorre a lista uma vez para atualizar a referência da **cauda**.

O critério pode ser `id` (comparação numérica), `titulo` ou `categoria` (texto normalizado, sem acento e sem diferenciar maiúsculas). A ordem pode ser crescente ou decrescente. Em caso de empate, o elemento da metade esquerda vem primeiro (`<=`), o que torna a ordenação **estável**.

### Exemplo (ordenar por ID)

```
[105 → 101 → 110 → 103]
dividir:      [105 → 101]            [110 → 103]
dividir:      [105]   [101]          [110]   [103]
intercalar:   [101 → 105]            [103 → 110]
intercalar:   [101 → 103 → 105 → 110]
```

### Análise

- A lista é dividida ao meio até chegar a nós isolados, o que gera **log₂ n níveis**.
- Em cada nível, dividir (achar o meio) e intercalar percorrem no total **n nós**, ou seja, O(n) por nível.
- **Tempo: O(n log n) no melhor, no médio e no pior caso.** Atualizar a cauda no final soma O(n), que não muda a ordem total.
- **Espaço extra: O(log n)** da pilha de recursão. Nenhum nó novo é criado: os próprios nós são religados.

---

## 3. Resumo Big-O das operações

| Operação | Método | Melhor | Pior | Justificativa |
|---|---|---|---|---|
| **Inserção** | `inserir_no_fim` | O(n) | O(n) | Ligar o nó na cauda custa O(1), mas **antes** a função percorre a lista toda para garantir que o ID é único. Se o ID não existe, isso exige n comparações. |
| Inserção sem checagem (uso interno) | `_anexar` | O(1) | O(1) | Usada só nos resultados da pesquisa, em que os IDs já são únicos. |
| **Busca por ID** | `buscar_por_id` | O(1) | O(n) | Busca linear (seção 1.1). |
| **Pesquisa por atributo** | `pesquisar` | Θ(n) | Θ(n) | Sempre percorre todos os nós (seção 1.2). |
| Listagem | `__iter__` | Θ(n) | Θ(n) | Visita todos os nós. |
| Atualização | `atualizar` | O(1) | O(n) | Buscar o nó custa O(n); alterar os campos custa O(1). |
| **Exclusão** | `remover` | O(1) | O(n) | Percorre a lista guardando o nó **anterior** até achar o ID, o que custa O(n). A religação (`anterior.proximo = atual.proximo`) custa O(1). O melhor caso é remover a cabeça. |
| **Ordenação** | `ordenar` (Merge Sort) | O(n log n) | O(n log n) | Seção 2. |
| Tamanho / lista vazia | `len`, `esta_vazia` | O(1) | O(1) | Contador `tamanho` e teste `cabeca is None`. |
| Carregar k exemplos | `carregar_exemplos` | O(k·(n+k)) | O(k·(n+k)) | São k inserções, cada uma com checagem de duplicidade sobre uma lista que cresce. |
| Liberar a lista | `limpar` | Θ(n) | Θ(n) | Desliga cada nó. |

### Observações de coerência com o código

- A **cauda** faz a inserção no fim custar O(1) na parte de encadeamento. Sem ela, seria preciso percorrer a lista inteira só para achar o último nó.
- Remover a cauda continua custando O(n): numa lista **simples**, o nó anterior à cauda só é encontrado percorrendo a lista. Uma lista **duplamente** encadeada resolveria isso em O(1), ao custo de uma referência extra por nó.
- No menu, as opções de atualizar e excluir chamam `buscar_por_id` antes, para mostrar o registro ao usuário, e depois chamam `atualizar`/`remover`, que percorrem a lista de novo. São **2 percursos**, O(2n), que continua sendo **O(n)**.
