"""Teste rápido da busca por pontuação (adicionado na integração; o código original não mudou).
Rodar na pasta busca/:  python -m pytest tests -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from base_conhecimento import BaseConhecimento, normalizar  # noqa: E402


def test_base_carrega_e_busca():
    base = BaseConhecimento("data/base_conhecimento.json")
    assert base.carregar()
    assert len(base.orientacoes) >= 10 and len(base.categorias()) >= 3
    pontos, melhor = base.buscar("Quero desistir de uma compra pela internet")[0]
    assert melhor.id == 1 and pontos >= 6


def test_normalizar():
    assert normalizar("Pix é Golpe?!") == " pix e golpe "
