"""
formato.py - formatação pt-BR e HTML seguro para as telas (Fase 3).

Todo texto que vem do usuário, do agente ou da API passa por `seguro()` antes de virar HTML:
o Streamlit só renderiza HTML com unsafe_allow_html, então escapar é obrigatório.
"""
import html
import re


def reais(valor, centavos: bool = True) -> str:
    """45 -> 'R$ 45,00'; 2300 -> 'R$ 2.300,00' (ou 'R$ 2.300' sem centavos)."""
    texto = f"{float(valor):,.2f}" if centavos else f"{float(valor):,.0f}"
    return "R$ " + texto.replace(",", "#").replace(".", ",").replace("#", ".")


def numero_br(valor) -> str:
    """6.1 -> '6,1'; 8.0 -> '8'."""
    return f"{float(valor):g}".replace(".", ",")


def seguro(texto) -> str:
    """Escapa HTML, mantém **negrito** e quebras de linha."""
    t = html.escape(str(texto or ""))
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return t.replace("\n", "<br>")


def mascarar(texto: str) -> str:
    """Esconde dígitos e e-mails do texto mostrado no chat (o original não fica na sessão)."""
    t = re.sub(r"\S+@\S+", "•••@•••", texto)
    return re.sub(r"\d", "•", t)


def separar_aviso(resposta: str) -> tuple[str, str]:
    """A resposta do agente termina com o aviso fixo ('Aviso: ...'): separa para mostrar menor."""
    corpo, _, aviso = resposta.partition("\n\nAviso:")
    return corpo.strip(), ("Aviso:" + aviso).strip() if aviso else ""
