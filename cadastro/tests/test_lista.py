"""
Testes automatizados da lista encadeada, pesquisa e ordenação.
Execução (na pasta do projeto):  python -m unittest -v tests/test_lista.py
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from servico import Servico                      # noqa: E402
from lista_encadeada import ListaEncadeada      # noqa: E402
from algoritmos import pesquisar, ordenar       # noqa: E402


def s(id_, titulo, cat="Saúde"):
    return Servico(id_, titulo, cat, "desc", "público", "canal")


def ids(lista):
    """Converte a lista em string '3,1,2' só para facilitar o assert."""
    return ",".join(str(x.id) for x in lista)


def lista_com(*servicos):
    lista = ListaEncadeada()
    for sv in servicos:
        lista.inserir_no_fim(sv)
    return lista


class TestListaVazia(unittest.TestCase):
    def setUp(self):
        self.lista = ListaEncadeada()

    def test_estado_inicial(self):
        self.assertTrue(self.lista.esta_vazia())
        self.assertEqual(len(self.lista), 0)
        self.assertIsNone(self.lista.cabeca)
        self.assertIsNone(self.lista.cauda)

    def test_operacoes_em_lista_vazia(self):
        self.assertIsNone(self.lista.buscar_por_id(1))
        self.assertIsNone(self.lista.remover(1))
        self.assertFalse(self.lista.atualizar(1, titulo="x"))
        self.assertTrue(pesquisar(self.lista, "titulo", "x").esta_vazia())
        ordenar(self.lista, "titulo")          # não deve gerar erro
        self.assertTrue(self.lista.esta_vazia())


class TestInsercaoEBusca(unittest.TestCase):
    def test_insere_no_fim_e_mantem_ordem(self):
        lista = lista_com(s(3, "C"), s(1, "A"), s(2, "B"))
        self.assertEqual(ids(lista), "3,1,2")
        self.assertEqual(len(lista), 3)
        self.assertEqual(lista.cabeca.dado.id, 3)
        self.assertEqual(lista.cauda.dado.id, 2)

    def test_rejeita_id_duplicado(self):
        lista = lista_com(s(1, "A"))
        self.assertFalse(lista.inserir_no_fim(s(1, "Outro")))
        self.assertEqual(len(lista), 1)
        self.assertEqual(lista.buscar_por_id(1).titulo, "A")

    def test_busca_existente_e_inexistente(self):
        lista = lista_com(s(1, "A"), s(2, "B"), s(3, "C"))
        self.assertEqual(lista.buscar_por_id(3).titulo, "C")
        self.assertIsNone(lista.buscar_por_id(99))


class TestAtualizacao(unittest.TestCase):
    def test_atualiza_campos_sem_trocar_id(self):
        lista = lista_com(s(1, "A"))
        self.assertTrue(lista.atualizar(1, titulo="Novo", id=50))
        self.assertEqual(lista.buscar_por_id(1).titulo, "Novo")
        self.assertIsNone(lista.buscar_por_id(50))


class TestRemocao(unittest.TestCase):
    def setUp(self):
        self.lista = lista_com(s(1, "A"), s(2, "B"), s(3, "C"), s(4, "D"))

    def test_remove_cabeca(self):
        self.assertEqual(self.lista.remover(1).id, 1)
        self.assertEqual(ids(self.lista), "2,3,4")
        self.assertEqual(self.lista.cabeca.dado.id, 2)

    def test_remove_meio(self):
        self.lista.remover(3)
        self.assertEqual(ids(self.lista), "1,2,4")

    def test_remove_cauda_e_insere_depois(self):
        self.lista.remover(4)
        self.assertEqual(self.lista.cauda.dado.id, 3)
        self.lista.inserir_no_fim(s(5, "E"))
        self.assertEqual(ids(self.lista), "1,2,3,5")

    def test_remove_todos(self):
        for i in (2, 4, 1, 3):
            self.lista.remover(i)
        self.assertTrue(self.lista.esta_vazia())
        self.assertIsNone(self.lista.cauda)
        self.assertEqual(len(self.lista), 0)

    def test_remove_inexistente(self):
        self.assertIsNone(self.lista.remover(99))
        self.assertEqual(len(self.lista), 4)


class TestPesquisa(unittest.TestCase):
    def test_ignora_maiusculas_e_acentos(self):
        lista = lista_com(s(1, "Vacinação", "Saúde"),
                          s(2, "RG", "Documentos"),
                          s(3, "Dentista", "Saúde"))
        r = pesquisar(lista, "categoria", "SAUDE")
        self.assertEqual(ids(r), "1,3")
        self.assertEqual(ids(pesquisar(lista, "titulo", "vacinacao")), "1")
        self.assertTrue(pesquisar(lista, "titulo", "xyz").esta_vazia())
        self.assertEqual(len(lista), 3)        # lista original intacta


class TestOrdenacao(unittest.TestCase):
    def setUp(self):
        self.lista = lista_com(s(5, "Ébano"), s(2, "banana"), s(9, "Abacate"),
                               s(1, "cereja"), s(7, "Damasco"))

    def test_ordena_por_id(self):
        ordenar(self.lista, "id")
        self.assertEqual(ids(self.lista), "1,2,5,7,9")
        self.assertEqual(self.lista.cauda.dado.id, 9)

    def test_ordena_por_titulo_desc(self):
        ordenar(self.lista, "titulo", crescente=False)
        self.assertEqual(ids(self.lista), "5,7,1,2,9")   # É,D,c,b,A

    def test_cauda_correta_apos_ordenar(self):
        ordenar(self.lista, "titulo")
        self.lista.inserir_no_fim(s(10, "Zz"))
        self.assertEqual(self.lista.cauda.dado.id, 10)
        self.assertEqual(len(self.lista), 6)

    def test_estavel_em_empates(self):
        lista = lista_com(s(3, "X", "Saúde"), s(1, "Y", "Documentos"),
                          s(2, "Z", "Saúde"))
        ordenar(lista, "categoria")
        self.assertEqual(ids(lista), "1,3,2")

    def test_um_elemento(self):
        lista = lista_com(s(1, "A"))
        ordenar(lista, "titulo")
        self.assertEqual(ids(lista), "1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
