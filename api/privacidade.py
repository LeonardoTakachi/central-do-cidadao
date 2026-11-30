"""
privacidade.py - filtro de dados pessoais aplicado a toda entrada de texto da API.

Reaproveita as expressões regulares do agente (agente/protecoes.py): CPF, RG, e-mail,
CEP, telefone, endereço e números com 7 ou mais dígitos viram "[TIPO OCULTO]" antes
de qualquer módulo ver o texto. A API não guarda mensagens nem as escreve em log.
"""
import modulos  # noqa: F401  (coloca agente/ no caminho)
from protecoes import proteger_dados

AVISO = ("Por segurança, removemos da sua mensagem o que parecia ser dado pessoal. "
         "Não envie CPF, RG, telefone, e-mail ou endereço.")


def limpar(texto: str) -> tuple[str, list[str]]:
    """Devolve (texto_sem_dados, tipos_encontrados)."""
    if not texto:
        return texto, []
    return proteger_dados(texto)


def limpar_campos(dados: dict, campos: list[str]) -> tuple[dict, list[str]]:
    """Aplica `limpar` em vários campos de texto de um dicionário."""
    tipos = []
    saida = dict(dados)
    for campo in campos:
        if isinstance(saida.get(campo), str):
            saida[campo], achados = limpar(saida[campo])
            tipos += achados
    return saida, sorted(set(tipos))
