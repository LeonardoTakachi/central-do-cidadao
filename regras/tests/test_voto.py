"""Testes do módulo de regras. Rodar na pasta regras/:  python -m pytest tests -q"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from voto import (EntradaInvalida, avaliar, regra_original,  # noqa: E402
                  situacao_voto, tabela_verdade)


def test_equivalencia_nas_combinacoes_validas():
    """Circuito simplificado == regra original nas 16 linhas (exceto impossíveis)."""
    validas = 0
    for n, a, b, c, d, p, o in tabela_verdade():
        if p is None:
            continue
        validas += 1
        assert (p, o) == regra_original(a, b, c, d), f"linha {n}"
    assert validas == 8  # linhas 0, 1, 8, 9, 12, 13, 14 e 15


def test_mintermos_do_relatorio():
    p_on = {n for n, *_, p, o in tabela_verdade() if p}
    o_on = {n for n, *_, p, o in tabela_verdade() if o}
    impossiveis = {n for n, *_, p, o in tabela_verdade() if p is None}
    assert p_on == {8, 9, 12, 13, 14, 15} - impossiveis
    assert o_on == {13}
    assert impossiveis == {2, 3, 4, 5, 6, 7, 10, 11}


@pytest.mark.parametrize("idade, alf, codigo", [
    (15, True, "nao_pode"), (16, True, "facultativo"), (17, False, "facultativo"),
    (18, True, "obrigatorio"), (40, False, "facultativo"), (70, True, "obrigatorio"),
    (71, True, "facultativo"), ("35", True, "obrigatorio"),
])
def test_situacoes(idade, alf, codigo):
    assert situacao_voto(idade, alf)["codigo"] == codigo


@pytest.mark.parametrize("idade", [-1, 131, "abc", "", "17.5", 3.5, True])
def test_entradas_invalidas(idade):
    with pytest.raises(EntradaInvalida):
        situacao_voto(idade, True)


def test_combinacao_impossivel_recusada():
    with pytest.raises(EntradaInvalida):
        avaliar(False, True, False, True)  # 18+ mas não 16+
