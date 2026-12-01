"""
/indicadores - números do painel do gestor (Modelagem Linear para Aprendizado de Máquina).

Com 30 atendimentos reais ou mais (registrados pelo totem em /atendimentos), usa a base real.
Com menos, continua na base SIMULADA de indicadores/dados/ e diz isso. A resposta sempre diz
qual base usou e quantos atendimentos reais já existem.
"""
from functools import lru_cache

import pandas as pd
from fastapi import APIRouter

import modulos  # noqa: F401
import analise
from gerar_dados_simulados import SAIDA as CSV_SIMULADO
from gerar_dados_simulados import gerar
from rotas import atendimentos

router = APIRouter(prefix="/indicadores", tags=["Indicadores"])

MINIMO_BASE_REAL = 30
COLUNAS_MODELOS = ["confianca_pontos", "tentativas", "tempo_s", "nota", "resolveu"]


@lru_cache(maxsize=1)
def _simulada() -> pd.DataFrame:
    if not CSV_SIMULADO.exists():
        CSV_SIMULADO.parent.mkdir(exist_ok=True)
        gerar().to_csv(CSV_SIMULADO, index=False)
    return pd.read_csv(CSV_SIMULADO)


def _base(colunas_obrigatorias=()) -> tuple[pd.DataFrame, str, int]:
    """(tabela, "real" ou "simulada", quantos atendimentos reais existem)."""
    real = atendimentos.tabela()
    n_reais = len(real)
    if colunas_obrigatorias:
        real = real.dropna(subset=list(colunas_obrigatorias))
    if len(real) >= MINIMO_BASE_REAL:
        return real, "real", n_reais
    return _simulada(), "simulada", n_reais


def _sobre_a_base(base: str, n_reais: int) -> dict:
    if base == "real":
        return {"base": "real", "atendimentos_reais": n_reais}
    return {"base": "simulada", "atendimentos_reais": n_reais, "minimo_para_base_real": MINIMO_BASE_REAL,
            "aviso": f"Base simulada: o totem registrou {n_reais} atendimento(s); "
                     f"a base real entra com {MINIMO_BASE_REAL} ou mais."}


@router.get("")
def painel():
    """Atendimentos, taxa de resolução, tempo médio, nota média e temas mais procurados."""
    df, base, n_reais = _base()
    p = analise.indicadores_painel(df)
    return {**_sobre_a_base(base, n_reais), **p,
            "taxa_resolucao": round(p["taxa_resolucao"], 3),
            "tempo_medio_s": round(p["tempo_medio_s"], 1),
            "nota_media": round(p["nota_media"], 2)}


@router.get("/modelos")
def modelos():
    """Resumo das regressões (questões 04 a 06 da GS). Na base real, só os atendimentos com confiança."""
    df, base, n_reais = _base(COLUNAS_MODELOS)
    biv = analise.bivariada(df)
    mult = analise.multivariada(df)
    log = analise.logistica(df)
    return {
        **_sobre_a_base(base, n_reais),
        "bivariada": {"x": biv["x"], "y": biv["y"], "pearson": round(biv["pearson"], 3),
                      "b0": round(biv["b0"], 3), "b1": round(biv["b1"], 3), "r2": round(biv["r2"], 3)},
        "multipla": {"y": mult["y"], "coef": {k: round(v, 4) for k, v in mult["coef"].items()},
                     "r2": round(mult["r2"], 3)},
        "logistica": {"coef": {k: round(v, 4) for k, v in log["coef"].items()},
                      "acuracia": round(log["acuracia"], 3), "matriz": log["matriz"].tolist()},
    }


ARQUIVO_JUIZ = modulos.RAIZ / "agente" / "resultados" / "julgamento.csv"


@router.get("/agente")
def agente():
    """Placar da última rodada do juiz LLM sobre o golden dataset (agente/resultados/julgamento.csv)."""
    if not ARQUIVO_JUIZ.exists():
        return {"disponivel": False, "mensagem": "Ainda não há rodada do juiz."}
    df = pd.read_csv(ARQUIVO_JUIZ, dtype={"id": int})
    golden = pd.read_csv(ARQUIVO_JUIZ.parents[1] / "golden.csv")
    if len(df) < len(golden):  # o juiz grava caso a caso: arquivo parcial = rodada em andamento
        return {"disponivel": False, "mensagem": "A rodada do juiz está em andamento."}
    certo = df["veredito"] == "correto"
    originais = df["id"] <= 26
    return {"disponivel": True, "corretos": int(certo.sum()), "total": int(len(df)),
            "originais": {"corretos": int((certo & originais).sum()), "total": int(originais.sum())},
            "novas": {"corretos": int((certo & ~originais).sum()), "total": int((~originais).sum())},
            "fonte": "Juiz LLM (openai/gpt-oss-20b) sobre o golden dataset"}
