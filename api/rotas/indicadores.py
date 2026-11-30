"""
/indicadores - números do painel do gestor (Modelagem Linear para Aprendizado de Máquina).

Por enquanto lê os atendimentos SIMULADOS de indicadores/dados/. Na Fase 5 a mesma rota
passa a ler os atendimentos anônimos do totem. A resposta sempre diz qual base usou.
"""
from functools import lru_cache

import pandas as pd
from fastapi import APIRouter

import modulos  # noqa: F401
import analise
from gerar_dados_simulados import SAIDA as CSV_SIMULADO
from gerar_dados_simulados import gerar

router = APIRouter(prefix="/indicadores", tags=["Indicadores"])


@lru_cache(maxsize=1)
def _base() -> pd.DataFrame:
    if not CSV_SIMULADO.exists():
        CSV_SIMULADO.parent.mkdir(exist_ok=True)
        gerar().to_csv(CSV_SIMULADO, index=False)
    return pd.read_csv(CSV_SIMULADO)


@router.get("")
def painel():
    """Atendimentos, taxa de resolução, tempo médio, nota média e temas mais procurados."""
    p = analise.indicadores_painel(_base())
    return {"base": "simulada", **p,
            "taxa_resolucao": round(p["taxa_resolucao"], 3),
            "tempo_medio_s": round(p["tempo_medio_s"], 1),
            "nota_media": round(p["nota_media"], 2)}


@router.get("/modelos")
def modelos():
    """Resumo das regressões (questões 04 a 06 da GS) sobre a mesma base."""
    df = _base()
    biv = analise.bivariada(df)
    mult = analise.multivariada(df)
    log = analise.logistica(df)
    return {
        "base": "simulada",
        "bivariada": {"x": biv["x"], "y": biv["y"], "pearson": round(biv["pearson"], 3),
                      "b0": round(biv["b0"], 3), "b1": round(biv["b1"], 3), "r2": round(biv["r2"], 3)},
        "multipla": {"y": mult["y"], "coef": {k: round(v, 4) for k, v in mult["coef"].items()},
                     "r2": round(mult["r2"], 3)},
        "logistica": {"coef": {k: round(v, 4) for k, v in log["coef"].items()},
                      "acuracia": round(log["acuracia"], 3), "matriz": log["matriz"].tolist()},
    }
