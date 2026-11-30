"""
main.py
Citizen Assist AI - Sistema de gerenciamento de serviços e orientações
ao cidadão (Global Solution 2026.2 - Data Structures and Algorithms).

Execução:  python main.py
"""

import sys

from servico import Servico, CATEGORIAS
from lista_encadeada import ListaEncadeada
from algoritmos import pesquisar, ordenar, ATRIBUTOS_PESQUISA, CRITERIOS_ORDENACAO
from dados_exemplo import gerar_servicos_exemplo

TAM_MAX_TEXTO = 200
LINHA = "-" * 64


class EntradaEncerrada(Exception):
    """Fim da entrada (Ctrl+D / Ctrl+Z) ou interrupção (Ctrl+C)."""


# ======================================================================
# Leitura e validação de entradas
# ======================================================================
def ler(prompt):
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        raise EntradaEncerrada()


def ler_inteiro(prompt, minimo=None, maximo=None, permitir_vazio=False):
    """
    Lê um número inteiro, repetindo até ser válido.
    Se permitir_vazio=True, Enter vazio retorna None.
    """
    while True:
        texto = ler(prompt).strip()
        if texto == "" and permitir_vazio:
            return None
        if texto == "":
            print("  [ERRO] Valor obrigatório. Digite um número.")
            continue
        try:
            valor = int(texto)
        except ValueError:
            print(f"  [ERRO] '{texto}' não é um número inteiro válido.")
            continue
        if minimo is not None and valor < minimo:
            print(f"  [ERRO] O valor deve ser maior ou igual a {minimo}.")
            continue
        if maximo is not None and valor > maximo:
            print(f"  [ERRO] O valor deve ser menor ou igual a {maximo}.")
            continue
        return valor


def ler_texto(prompt, obrigatorio=True):
    """Lê texto, rejeitando vazio (se obrigatório) e textos muito longos."""
    while True:
        texto = ler(prompt).strip()
        if texto == "" and obrigatorio:
            print("  [ERRO] Campo obrigatório. Não pode ficar vazio.")
            continue
        if len(texto) > TAM_MAX_TEXTO:
            print(f"  [ERRO] Máximo de {TAM_MAX_TEXTO} caracteres.")
            continue
        return texto


def ler_categoria(permitir_vazio=False):
    """Mostra as categorias numeradas e retorna a escolhida."""
    print("  Categorias:")
    numero = 1
    for nome in CATEGORIAS:
        print(f"    {numero} - {nome}")
        numero += 1
    sufixo = " (Enter para manter)" if permitir_vazio else ""
    opcao = ler_inteiro(f"  Categoria [1-{len(CATEGORIAS)}]{sufixo}: ",
                        1, len(CATEGORIAS), permitir_vazio)
    return None if opcao is None else CATEGORIAS[opcao - 1]


def ler_sim_nao(prompt):
    while True:
        resp = ler(prompt).strip().lower()
        if resp in ("s", "sim"):
            return True
        if resp in ("n", "nao", "não"):
            return False
        print("  [ERRO] Responda com S ou N.")


def escolher_opcao(titulo, opcoes):
    """opcoes: dict {chave: rótulo}. Retorna a chave escolhida."""
    print(f"  {titulo}")
    chaves = tuple(opcoes.keys())
    for i in range(len(chaves)):
        print(f"    {i + 1} - {opcoes[chaves[i]]}")
    escolha = ler_inteiro(f"  Opção [1-{len(chaves)}]: ", 1, len(chaves))
    return chaves[escolha - 1]


def lista_vazia(lista):
    if lista.esta_vazia():
        print("  [AVISO] Nenhum serviço cadastrado. A lista está vazia.")
        return True
    return False


def imprimir_tabela(lista):
    print(f"  {'ID':>4} | {'Título':<38} | Categoria")
    print("  " + LINHA)
    for servico in lista:              # percurso da lista encadeada
        print("  " + servico.resumo())
    print("  " + LINHA)
    print(f"  Total: {len(lista)} registro(s)")


# ======================================================================
# Operações do menu
# ======================================================================
def cadastrar(lista):
    print("\n== CADASTRAR SERVIÇO ==")
    while True:
        id_servico = ler_inteiro("  ID (inteiro positivo): ", minimo=1)
        if lista.contem_id(id_servico):
            print(f"  [ERRO] Já existe um serviço com o ID {id_servico}. "
                  "Informe outro ID.")
            continue
        break
    titulo = ler_texto("  Título: ")
    categoria = ler_categoria()
    descricao = ler_texto("  Descrição: ")
    publico = ler_texto("  Público-alvo: ")
    canal = ler_texto("  Canal ou local de atendimento: ")
    horario = ler_texto("  Horário (opcional, Enter para pular): ",
                        obrigatorio=False)

    novo = Servico(id_servico, titulo, categoria, descricao,
                   publico, canal, horario)
    if lista.inserir_no_fim(novo):
        print(f"  [OK] Serviço {id_servico} cadastrado com sucesso.")
    else:
        print(f"  [ERRO] ID {id_servico} duplicado. Cadastro cancelado.")


def consultar(lista):
    print("\n== CONSULTAR POR ID ==")
    if lista_vazia(lista):
        return
    id_servico = ler_inteiro("  ID: ", minimo=1)
    servico = lista.buscar_por_id(id_servico)
    if servico is None:
        print(f"  [AVISO] Serviço com ID {id_servico} não encontrado.")
    else:
        print(servico)


def listar(lista):
    print("\n== LISTA DE SERVIÇOS ==")
    if lista_vazia(lista):
        return
    imprimir_tabela(lista)


def atualizar(lista):
    print("\n== ATUALIZAR SERVIÇO ==")
    if lista_vazia(lista):
        return
    id_servico = ler_inteiro("  ID do serviço a atualizar: ", minimo=1)
    servico = lista.buscar_por_id(id_servico)
    if servico is None:
        print(f"  [AVISO] Serviço com ID {id_servico} não encontrado.")
        return

    print("  Dados atuais:")
    print(servico)
    print("  Digite o novo valor ou apenas Enter para manter o atual.")

    novos = {}
    for campo, rotulo in (("titulo", "Título"), ("descricao", "Descrição"),
                          ("publico_alvo", "Público-alvo"),
                          ("canal", "Canal/Local"), ("horario", "Horário")):
        valor = ler_texto(f"  {rotulo} [{getattr(servico, campo)}]: ",
                          obrigatorio=False)
        if valor != "":
            novos[campo] = valor
    categoria = ler_categoria(permitir_vazio=True)
    if categoria is not None:
        novos["categoria"] = categoria

    if not novos:
        print("  [AVISO] Nenhum campo alterado.")
        return
    lista.atualizar(id_servico, **novos)
    print(f"  [OK] Serviço {id_servico} atualizado "
          f"({len(novos)} campo(s) alterado(s)).")


def excluir(lista):
    print("\n== EXCLUIR SERVIÇO ==")
    if lista_vazia(lista):
        return
    id_servico = ler_inteiro("  ID do serviço a excluir: ", minimo=1)
    servico = lista.buscar_por_id(id_servico)
    if servico is None:
        print(f"  [AVISO] Serviço com ID {id_servico} não encontrado.")
        return
    print(servico)
    if not ler_sim_nao("  Confirma a exclusão? (S/N): "):
        print("  [AVISO] Exclusão cancelada.")
        return
    lista.remover(id_servico)
    print(f"  [OK] Serviço {id_servico} excluído. "
          f"Restam {len(lista)} registro(s).")


def pesquisar_menu(lista):
    print("\n== PESQUISAR SERVIÇOS ==")
    if lista_vazia(lista):
        return
    atributo = escolher_opcao("Pesquisar por:", ATRIBUTOS_PESQUISA)
    termo = ler_texto(f"  Termo para {ATRIBUTOS_PESQUISA[atributo]}: ")
    resultado = pesquisar(lista, atributo, termo)
    if resultado.esta_vazia():
        print(f"  [AVISO] Nenhum serviço encontrado com "
              f"{ATRIBUTOS_PESQUISA[atributo]} contendo '{termo}'.")
    else:
        imprimir_tabela(resultado)


def ordenar_menu(lista):
    print("\n== ORDENAR SERVIÇOS ==")
    if lista_vazia(lista):
        return
    criterio = escolher_opcao("Ordenar por:", CRITERIOS_ORDENACAO)
    sentido = escolher_opcao("Sentido:", {"asc": "Crescente (A-Z / menor primeiro)",
                                          "desc": "Decrescente (Z-A / maior primeiro)"})
    ordenar(lista, criterio, crescente=(sentido == "asc"))
    print(f"  [OK] Lista ordenada por {CRITERIOS_ORDENACAO[criterio]} "
          f"({'crescente' if sentido == 'asc' else 'decrescente'}) "
          "com Merge Sort.")
    imprimir_tabela(lista)


def carregar_exemplos(lista):
    print("\n== CARREGAR DADOS DE EXEMPLO ==")
    inseridos = ignorados = 0
    for servico in gerar_servicos_exemplo():
        if lista.inserir_no_fim(servico):
            inseridos += 1
        else:
            ignorados += 1
    print(f"  [OK] {inseridos} serviço(s) carregado(s)."
          + (f" {ignorados} ignorado(s) por ID já existente." if ignorados else ""))


# ======================================================================
# Menu principal
# ======================================================================
MENU = """
================================================================
              CITIZEN ASSIST AI - Serviços ao Cidadão
================================================================
  1 - Cadastrar serviço
  2 - Consultar serviço por ID
  3 - Listar todos os serviços
  4 - Atualizar serviço
  5 - Excluir serviço
  6 - Pesquisar (título, categoria ou público-alvo)
  7 - Ordenar (ID, título ou categoria)
  8 - Carregar dados de exemplo
  0 - Sair
================================================================"""

ACOES = {1: cadastrar, 2: consultar, 3: listar, 4: atualizar,
         5: excluir, 6: pesquisar_menu, 7: ordenar_menu, 8: carregar_exemplos}


def main():
    lista = ListaEncadeada()
    try:
        while True:
            print(MENU)
            print(f"  Registros cadastrados: {len(lista)}")
            texto = ler("Escolha uma opção: ").strip()
            try:
                opcao = int(texto)
            except ValueError:
                print(f"  [ERRO] Opção inválida: '{texto}'. Digite um número de 0 a 8.")
                continue
            if opcao == 0:
                break
            acao = ACOES.get(opcao)
            if acao is None:
                print(f"  [ERRO] Opção {opcao} não existe. Digite um número de 0 a 8.")
                continue
            acao(lista)
    except EntradaEncerrada:
        print("\n  Entrada encerrada.")
    finally:
        lista.limpar()
        print("  Recursos liberados. Até logo!")


if __name__ == "__main__":
    sys.exit(main())
