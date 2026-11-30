"""Testes da frota. Rodar na pasta frota/:  python -m pytest tests -q"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import frota  # noqa: E402


def test_sistema_spd_e_solucao():
    info = frota.analisar_sistema()
    assert info["tipo"] == "SPD"
    assert frota.distribuicao_atual().tolist() == [12, 20, 16, 24]
    assert frota.verificar([12, 20, 16, 24])


def test_necessidade_soma_72():
    nec = frota.necessidade()
    assert nec.tolist() == [14, 19, 18, 21]
    assert nec.sum() == 72


def test_transformacao_atinge_necessidade():
    M = frota.matriz_redistribuicao()
    nova = frota.aplicar(M, frota.distribuicao_atual())
    assert np.allclose(nova, [14, 19, 18, 21])


def test_propriedades_da_matriz():
    M = frota.matriz_redistribuicao()
    assert frota.preserva_total(M)
    assert frota.nao_negativa(M)
    # vale para qualquer frota não negativa, não só a atual
    rng = np.random.default_rng(0)
    for _ in range(100):
        x = rng.integers(0, 50, size=4)
        y = frota.aplicar(M, x)
        assert np.isclose(y.sum(), x.sum()) and (y >= -1e-9).all()


def test_resumo_serializavel():
    r = frota.resumo()
    assert r["proposta"] == [14, 19, 18, 21] and r["total"] == 72
