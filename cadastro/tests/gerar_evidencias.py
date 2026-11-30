"""
Executa o menu do sistema com roteiros de entrada pré-definidos e salva a
saída do terminal em docs/evidencias/. O texto digitado aparece logo após
cada pergunta, como se tivesse sido digitado pelo usuário.

Execução (na pasta do projeto):  python tests/gerar_evidencias.py
"""

import builtins
import contextlib
import io
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import main as sistema  # noqa: E402

SAIDA = os.path.join(RAIZ, "docs", "evidencias")

# Cada cenário: (arquivo, título, entradas digitadas em sequência)
CENARIOS = (
    ("CT01_lista_vazia", "Operações sobre lista vazia",
     ["3", "2", "5", "4", "6", "7", "0"]),
    ("CT02_cadastro_valido", "Cadastro válido e consulta",
     ["1", "1", "Emissão de CPF", "1", "Inscrição e regularização do CPF.",
      "Todos os cidadãos", "Receita Federal - site oficial", "24h online",
      "2", "1", "0"]),
    ("CT03_cadastro_entradas_invalidas", "Cadastro com entradas inválidas",
     ["1", "abc", "-5", "", "20", "", "Bolsa Atleta", "9", "x", "4",
      "", "Auxílio para atletas da cidade.", "", "Atletas federados",
      "", "Secretaria de Esportes", "", "3", "0"]),
    ("CT04_id_duplicado", "Cadastro com ID duplicado",
     ["8", "1", "105", "200", "Feira de empregos", "5",
      "Feira mensal com vagas locais.", "Desempregados", "Praça central", "",
      "8", "3", "0"]),
    ("CT05_listar_multiplos", "Carregar e listar múltiplos registros",
     ["8", "3", "0"]),
    ("CT06_consulta_por_id", "Consulta por ID existente e inexistente",
     ["8", "2", "103", "2", "999", "2", "dez", "110", "0"]),
    ("CT07_atualizacao", "Atualização de registro",
     ["8", "4", "101", "CadÚnico - Inscrição e Atualização", "", "",
      "CRAS ou Prefeitura", "", "", "4", "999", "4", "102", "", "", "", "",
      "", "", "2", "101", "0"]),
    ("CT08_exclusao", "Exclusão (cabeça, meio, cauda, cancelada, inexistente)",
     ["8", "3", "5", "105", "s", "5", "103", "talvez", "s", "5", "104", "S",
      "5", "110", "n", "5", "999", "3", "0"]),
    ("CT09_pesquisa", "Pesquisa por categoria, título e público-alvo",
     ["8", "6", "2", "saude", "6", "1", "CARTEIRA", "6", "3", "idosos",
      "6", "1", "passaporte", "6", "5", "1", "", "rg", "0"]),
    ("CT10_ordenacao", "Ordenação por título, ID e categoria",
     ["8", "7", "2", "1", "7", "1", "2", "7", "3", "1", "0"]),
    ("CT11_menu_invalido", "Opções de menu inválidas",
     ["abc", "15", "-1", "", "2.5", "0"]),
)


def executar(entradas):
    """Roda main() alimentando input() com as entradas e captura a saída."""
    fila = iter(entradas)
    buffer = io.StringIO()
    input_original = builtins.input

    def input_falso(prompt=""):
        try:
            valor = next(fila)
        except StopIteration:
            raise EOFError
        print(prompt + valor)          # ecoa o que foi "digitado"
        return valor

    builtins.input = input_falso
    try:
        with contextlib.redirect_stdout(buffer):
            sistema.main()
    finally:
        builtins.input = input_original
    return buffer.getvalue()


def main():
    os.makedirs(SAIDA, exist_ok=True)
    for arquivo, titulo, entradas in CENARIOS:
        saida = executar(entradas)
        caminho = os.path.join(SAIDA, arquivo + ".txt")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(f"### {arquivo} - {titulo}\n")
            f.write(f"### Entradas: {entradas}\n\n")
            f.write(saida)
        print(f"Gerado: {caminho}")


if __name__ == "__main__":
    main()
