"""
algoritmos.py
Algoritmos de pesquisa e ordenação implementados sobre a ListaEncadeada.
Não usam sorted(), list.sort() nem listas nativas como apoio.
"""

import unicodedata

from lista_encadeada import ListaEncadeada, No

# Atributos que podem ser usados para pesquisa e ordenação
ATRIBUTOS_PESQUISA = {"titulo": "Título", "categoria": "Categoria",
                      "publico_alvo": "Público-alvo"}
CRITERIOS_ORDENACAO = {"id": "ID", "titulo": "Título",
                       "categoria": "Categoria"}


def normalizar(texto):
    """Minúsculas e sem acento, para comparar 'Saúde' == 'saude'."""
    sem_acento = unicodedata.normalize("NFD", str(texto))
    sem_acento = "".join(c for c in sem_acento
                         if unicodedata.category(c) != "Mn")
    return sem_acento.casefold().strip()


# ======================================================================
# PESQUISA LINEAR POR ATRIBUTO
# ======================================================================
def pesquisar(lista, atributo, termo):
    """
    Pesquisa sequencial: percorre todos os n nós e copia para uma NOVA
    ListaEncadeada os registros cujo atributo contém o termo
    (sem diferenciar maiúsculas/acentos).

    Custo: O(n · m), onde m é o tamanho do texto comparado; tratando o
    tamanho dos textos como constante, O(n). Sempre percorre a lista
    inteira, pois pode haver vários resultados.
    """
    resultado = ListaEncadeada()
    termo_norm = normalizar(termo)
    atual = lista.cabeca
    while atual is not None:
        valor = getattr(atual.dado, atributo)
        if termo_norm in normalizar(valor):
            # os IDs já são únicos, então inserir direto pela cauda
            # evita a checagem O(n) de duplicidade a cada inserção
            _anexar(resultado, atual.dado)
        atual = atual.proximo
    return resultado


def _anexar(lista, dado):
    """Inserção O(1) pela cauda, sem checar duplicidade (uso interno)."""
    novo = No(dado)
    if lista.cabeca is None:
        lista.cabeca = lista.cauda = novo
    else:
        lista.cauda.proximo = novo
        lista.cauda = novo
    lista.tamanho += 1


# ======================================================================
# ORDENAÇÃO: MERGE SORT EM LISTA ENCADEADA
# ======================================================================
def _chave(servico, criterio):
    valor = getattr(servico, criterio)
    return valor if criterio == "id" else normalizar(valor)


def _dividir(cabeca):
    """
    Divide a lista ao meio usando a técnica 'lento/rápido'
    (o rápido anda 2 nós, o lento anda 1). O(n).
    Retorna a cabeça da segunda metade.
    """
    lento = cabeca
    rapido = cabeca.proximo
    while rapido is not None and rapido.proximo is not None:
        lento = lento.proximo
        rapido = rapido.proximo.proximo
    meio = lento.proximo
    lento.proximo = None          # corta a lista em duas
    return meio


def _intercalar(a, b, criterio, crescente):
    """
    Intercala (merge) duas listas já ordenadas, religando os nós
    existentes (não cria nós novos). O(n). Estável: em caso de empate,
    mantém primeiro o elemento da lista da esquerda.
    """
    sentinela = _NoSentinela()
    ultimo = sentinela
    while a is not None and b is not None:
        ka, kb = _chave(a.dado, criterio), _chave(b.dado, criterio)
        pega_a = ka <= kb if crescente else ka >= kb
        if pega_a:
            ultimo.proximo = a
            a = a.proximo
        else:
            ultimo.proximo = b
            b = b.proximo
        ultimo = ultimo.proximo
    ultimo.proximo = a if a is not None else b
    return sentinela.proximo


class _NoSentinela:
    """Nó auxiliar só para simplificar o merge."""
    def __init__(self):
        self.proximo = None


def _merge_sort(cabeca, criterio, crescente):
    if cabeca is None or cabeca.proximo is None:   # 0 ou 1 nó
        return cabeca
    meio = _dividir(cabeca)
    esquerda = _merge_sort(cabeca, criterio, crescente)
    direita = _merge_sort(meio, criterio, crescente)
    return _intercalar(esquerda, direita, criterio, crescente)


def ordenar(lista, criterio="id", crescente=True):
    """
    Ordena a lista encadeada IN-PLACE com Merge Sort.
    - log2(n) níveis de divisão, cada nível faz O(n) trabalho
      -> O(n log n) em todos os casos (melhor, médio e pior).
    - Espaço extra: O(log n) da pilha de recursão (só religa nós).
    Ao final, reposiciona a cauda (O(n)).
    """
    if criterio not in CRITERIOS_ORDENACAO:
        raise ValueError(f"Critério inválido: {criterio}")

    lista.cabeca = _merge_sort(lista.cabeca, criterio, crescente)

    # atualiza a cauda percorrendo até o último nó
    atual = lista.cabeca
    while atual is not None and atual.proximo is not None:
        atual = atual.proximo
    lista.cauda = atual
