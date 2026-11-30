"""
lista_encadeada.py
Lista simplesmente encadeada implementada pela equipe.

A lista nativa do Python ([]) NÃO é usada para armazenar os registros:
cada registro fica dentro de um objeto No, e os nós são ligados por
referências explícitas (atributo `proximo`).
"""


class No:
    """Nó da lista: guarda um dado e a referência para o próximo nó."""

    def __init__(self, dado):
        self.dado = dado
        self.proximo = None


class ListaEncadeada:
    """
    Lista simplesmente encadeada com ponteiros para cabeça e cauda.

        cabeca -> [No] -> [No] -> [No] -> None
                                    ^
                                  cauda
    """

    def __init__(self):
        self.cabeca = None   # primeiro nó
        self.cauda = None    # último nó (permite inserir no fim em O(1))
        self.tamanho = 0     # quantidade de nós

    # ------------------------------------------------------------------
    # Consultas básicas
    # ------------------------------------------------------------------
    def esta_vazia(self):
        return self.cabeca is None

    def __len__(self):
        return self.tamanho

    def __iter__(self):
        """Percurso: visita os nós da cabeça até o fim. O(n)."""
        atual = self.cabeca
        while atual is not None:
            yield atual.dado
            atual = atual.proximo

    # ------------------------------------------------------------------
    # Busca
    # ------------------------------------------------------------------
    def buscar_por_id(self, id_servico):
        """
        Busca linear (sequencial) pelo identificador.
        Melhor caso O(1) (é a cabeça), pior caso O(n) (último ou inexistente).
        Retorna o objeto Servico ou None.
        """
        atual = self.cabeca
        while atual is not None:
            if atual.dado.id == id_servico:
                return atual.dado
            atual = atual.proximo
        return None

    def contem_id(self, id_servico):
        return self.buscar_por_id(id_servico) is not None

    # ------------------------------------------------------------------
    # Inserção
    # ------------------------------------------------------------------
    def inserir_no_fim(self, servico):
        """
        Insere no fim da lista, garantindo ID único.
        - Verificar duplicidade: O(n) (percorre a lista)
        - Encadear o novo nó usando a cauda: O(1)
        Total: O(n).
        Retorna True se inseriu, False se o ID já existe.
        """
        if self.contem_id(servico.id):
            return False

        novo = No(servico)
        if self.esta_vazia():
            self.cabeca = novo
            self.cauda = novo
        else:
            self.cauda.proximo = novo
            self.cauda = novo
        self.tamanho += 1
        return True

    # ------------------------------------------------------------------
    # Atualização
    # ------------------------------------------------------------------
    def atualizar(self, id_servico, **novos_valores):
        """
        Localiza o registro (O(n)) e altera os campos informados (O(1)).
        O ID não pode ser alterado. Retorna True se atualizou.
        """
        servico = self.buscar_por_id(id_servico)
        if servico is None:
            return False
        for campo, valor in novos_valores.items():
            if campo == "id" or not hasattr(servico, campo):
                continue
            setattr(servico, campo, valor)
        return True

    # ------------------------------------------------------------------
    # Remoção
    # ------------------------------------------------------------------
    def remover(self, id_servico):
        """
        Remove o nó com o ID informado, religando os vizinhos.
        Trata 3 casos: remover a cabeça, um nó do meio e a cauda.
        Custo O(n) por causa da busca do nó e do seu anterior.
        Retorna o Servico removido ou None se não encontrado.
        """
        anterior = None
        atual = self.cabeca

        while atual is not None and atual.dado.id != id_servico:
            anterior = atual
            atual = atual.proximo

        if atual is None:          # lista vazia ou ID inexistente
            return None

        if anterior is None:       # caso 1: é a cabeça
            self.cabeca = atual.proximo
        else:                      # casos 2 e 3: meio ou cauda
            anterior.proximo = atual.proximo

        if atual is self.cauda:    # caso 3: era a cauda -> cauda recua
            self.cauda = anterior

        atual.proximo = None       # desliga o nó removido da lista
        self.tamanho -= 1
        return atual.dado

    def limpar(self):
        """Desfaz todos os encadeamentos (usado ao encerrar). O(n)."""
        atual = self.cabeca
        while atual is not None:
            seguinte = atual.proximo
            atual.proximo = None
            atual = seguinte
        self.cabeca = None
        self.cauda = None
        self.tamanho = 0
