"""Testes da análise. Rodar na pasta indicadores/:  python -m pytest tests -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analise  # noqa: E402
from gerar_dados_simulados import gerar  # noqa: E402


def test_relatorio_completo(tmp_path, monkeypatch):
    csv = tmp_path / "atend.csv"
    gerar(n=200, semente=3).to_csv(csv, index=False)
    monkeypatch.setattr(analise, "FIGURAS", tmp_path / "fig")
    r = analise.relatorio(csv)
    assert 0 <= r["prob"]["P(X<media)"] <= 1
    assert r["teste_a"]["lado"] == "menor" and r["teste_b"]["alfa"] == 0.09
    assert r["biv"]["b1"] > 0 and 0 <= r["biv"]["r2"] <= 1
    assert set(r["mult"]["xs"]) == {"tempo_s", "tentativas", "confianca_pontos"}
    assert r["log"]["matriz"].sum() == 200 and 0 <= r["log"]["acuracia"] <= 1
    assert all(f.exists() for f in r["figuras"])
    assert r["painel"]["atendimentos"] == 200


def test_classificacao_probabilidade():
    assert analise.classificar(0.01) == "evento raro"
    assert analise.classificar(0.5) == "evento equiprovável"
    assert analise.classificar(0.99) == "evento quase certo"
