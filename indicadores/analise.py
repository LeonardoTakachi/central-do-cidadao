"""
analise.py - indicadores estatísticos dos atendimentos (Modelagem Linear para Aprendizado de Máquina).

Aplica os métodos da GS de Modelagem Linear aos atendimentos do totem:
  02 probabilidade (normal)       03 testes de hipótese para a média
  04 análise bivariada            05 análise multivariada (regressão múltipla)
  06 regressão logística binária  07 relatório com tabelas, gráficos e interpretação

Uso:  python analise.py [caminho.csv]      (padrão: dados/atendimentos_simulados.csv)
Colunas esperadas: tema, caracteres, confianca_pontos, tentativas, tempo_s, nota, resolveu
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from scipy import stats  # noqa: E402
from sklearn.metrics import accuracy_score, confusion_matrix  # noqa: E402

PASTA = Path(__file__).resolve().parent
PADRAO = PASTA / "dados" / "atendimentos_simulados.csv"
FIGURAS = PASTA / "resultados"


# ---------------------------------------------------------------- 02
def classificar(p: float) -> str:
    if p < 0.05:
        return "evento raro"
    if p < 0.4:
        return "evento pouco provável"
    if p <= 0.6:
        return "evento equiprovável"
    if p <= 0.95:
        return "evento provável"
    return "evento quase certo"


def probabilidades(x: pd.Series) -> dict:
    mu, sigma = x.mean(), x.std(ddof=0)
    p_menor_media = stats.norm.cdf(x.mean(), mu, sigma)
    p_maior_mediana = 1 - stats.norm.cdf(x.median(), mu, sigma)
    return {"media": mu, "desvio": sigma, "mediana": x.median(),
            "P(X<media)": p_menor_media, "classe_a": classificar(p_menor_media),
            "P(X>mediana)": p_maior_mediana, "classe_b": classificar(p_maior_mediana)}


# ---------------------------------------------------------------- 03
def teste_z(x: pd.Series, n: int, alfa: float, lado: str, semente=1) -> dict:
    """Teste Z para a média com sigma = desvio populacional dos dados.
    H0: mu_amostra = mu_pop.  lado='menor' (H1: <) ou 'maior' (H1: >)."""
    mu0, sigma = x.mean(), x.std(ddof=0)
    amostra = x.sample(n, random_state=semente)
    z = (amostra.mean() - mu0) / (sigma / np.sqrt(n))
    z_critico = stats.norm.ppf(alfa) if lado == "menor" else stats.norm.ppf(1 - alfa)
    rejeita = z < z_critico if lado == "menor" else z > z_critico
    return {"n": n, "alfa": alfa, "lado": lado, "media_amostral": amostra.mean(), "mu0": mu0,
            "z": z, "z_critico": z_critico, "rejeita_H0": bool(rejeita)}


# ---------------------------------------------------------------- 04
def bivariada(df: pd.DataFrame, x="tentativas", y="tempo_s", prever=3) -> dict:
    cov = df[[x, y]].cov().iloc[0, 1]
    r, p_r = stats.pearsonr(df[x], df[y])
    modelo = sm.OLS(df[y], sm.add_constant(df[x])).fit()
    b0, b1 = modelo.params
    return {"x": x, "y": y, "covariancia": cov, "pearson": r, "p_pearson": p_r,
            "b0": b0, "b1": b1, "r2": modelo.rsquared, "F": modelo.fvalue, "p_F": modelo.f_pvalue,
            "previsao_x": prever, "previsao_y": b0 + b1 * prever, "modelo": modelo}


# ---------------------------------------------------------------- 05
def multivariada(df: pd.DataFrame, y="nota", xs=("tempo_s", "tentativas", "confianca_pontos"),
                 novo=None) -> dict:
    xs = list(xs)
    modelo = sm.OLS(df[y], sm.add_constant(df[xs])).fit()
    novo = novo or {"tempo_s": 60, "tentativas": 1, "confianca_pontos": 7}
    previsao = float(modelo.predict(pd.DataFrame([{"const": 1.0, **novo}])[["const"] + xs]).iloc[0])
    return {"y": y, "xs": xs, "coef": modelo.params.to_dict(), "r2": modelo.rsquared,
            "F": modelo.fvalue, "p_F": modelo.f_pvalue, "cov": df[[y] + xs].cov(),
            "corr": df[[y] + xs].corr(), "novo": novo, "previsao": previsao, "modelo": modelo}


# ---------------------------------------------------------------- 06
def logistica(df: pd.DataFrame, y="resolveu", xs=("confianca_pontos", "tentativas", "tempo_s"),
              novo=None) -> dict:
    xs = list(xs)
    X = sm.add_constant(df[xs])
    modelo = sm.Logit(df[y], X).fit(disp=False)
    prob = modelo.predict(X)
    pred = (prob >= 0.5).astype(int)
    novo = novo or {"confianca_pontos": 3, "tentativas": 3, "tempo_s": 90}
    p_novo = float(modelo.predict(pd.DataFrame([{"const": 1.0, **novo}])[["const"] + xs]).iloc[0])
    return {"coef": modelo.params.to_dict(), "matriz": confusion_matrix(df[y], pred),
            "acuracia": accuracy_score(df[y], pred), "novo": novo, "p_novo": p_novo,
            "classe_novo": int(p_novo >= 0.5), "modelo": modelo}


# ---------------------------------------------------------------- 07
def graficos(df: pd.DataFrame, biv: dict, mult: dict) -> list:
    FIGURAS.mkdir(exist_ok=True)
    arquivos = []
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(df[biv["x"]], df[biv["y"]], alpha=0.4)
    xs = np.linspace(df[biv["x"]].min(), df[biv["x"]].max(), 50)
    ax.plot(xs, biv["b0"] + biv["b1"] * xs, color="C1", label=f"y = {biv['b0']:.1f} + {biv['b1']:.1f}x")
    ax.set(title="Tempo de atendimento × tentativas", xlabel="Tentativas", ylabel="Tempo (s)")
    ax.legend()
    fig.tight_layout()
    arquivos.append(FIGURAS / "dispersao_tempo_tentativas.png")
    fig.savefig(arquivos[-1], dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 4))
    corr = mult["corr"]
    im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=30, ha="right")
    ax.set_yticks(range(len(corr)), corr.columns)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=9)
    fig.colorbar(im)
    ax.set_title("Correlação de Pearson")
    fig.tight_layout()
    arquivos.append(FIGURAS / "correlacao.png")
    fig.savefig(arquivos[-1], dpi=120)
    plt.close(fig)
    return arquivos


def indicadores_painel(df: pd.DataFrame) -> dict:
    """Números simples para o painel do gestor (Fase 3)."""
    return {"atendimentos": int(len(df)), "taxa_resolucao": float(df["resolveu"].mean()),
            "tempo_medio_s": float(df["tempo_s"].mean()), "nota_media": float(df["nota"].mean()),
            "por_tema": df["tema"].value_counts().to_dict()}


def relatorio(caminho=PADRAO) -> dict:
    df = pd.read_csv(caminho)
    prob = probabilidades(df["tempo_s"])
    t_a = teste_z(df["tempo_s"], n=20, alfa=0.06, lado="menor")
    t_b = teste_z(df["tempo_s"], n=25, alfa=0.09, lado="maior")
    biv = bivariada(df)
    mult = multivariada(df)
    log = logistica(df)
    figs = graficos(df, biv, mult)
    return {"df": df, "prob": prob, "teste_a": t_a, "teste_b": t_b, "biv": biv,
            "mult": mult, "log": log, "figuras": figs, "painel": indicadores_painel(df)}


def main():
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else PADRAO
    r = relatorio(caminho)
    p, a, b = r["prob"], r["teste_a"], r["teste_b"]
    print(f"Base: {caminho.name} ({len(r['df'])} atendimentos)\n")
    print("02 Probabilidade (tempo_s ~ Normal)")
    print(f"  P(X < média)   = {p['P(X<media)']:.3f}  -> {p['classe_a']}")
    print(f"  P(X > mediana) = {p['P(X>mediana)']:.3f}  -> {p['classe_b']}")
    print("03 Testes de hipótese (Z)")
    for t in (a, b):
        print(f"  H1: média {t['lado']} | n={t['n']} α={t['alfa']:.0%} | z={t['z']:.2f} "
              f"z_crít={t['z_critico']:.2f} -> {'rejeita' if t['rejeita_H0'] else 'não rejeita'} H0")
    bv = r["biv"]
    print(f"04 Bivariada: cov={bv['covariancia']:.2f}  r={bv['pearson']:.2f}  "
          f"y = {bv['b0']:.2f} + {bv['b1']:.2f}x  R²={bv['r2']:.2f}  F={bv['F']:.1f} (p={bv['p_F']:.1e})")
    print(f"    previsão: {bv['previsao_x']} tentativas -> {bv['previsao_y']:.0f} s")
    m = r["mult"]
    eq = " ".join(f"{v:+.3f}·{k}" for k, v in m["coef"].items() if k != "const")
    print(f"05 Múltipla: nota = {m['coef']['const']:.2f} {eq}  R²={m['r2']:.2f}  F={m['F']:.1f}")
    print(f"    previsão para {m['novo']}: nota {m['previsao']:.1f}")
    lg = r["log"]
    print(f"06 Logística: acurácia={lg['acuracia']:.1%}  matriz={lg['matriz'].tolist()}")
    print(f"    {lg['novo']} -> P(resolver)={lg['p_novo']:.2f} (classe {lg['classe_novo']})")
    print(f"07 Gráficos: {', '.join(f.name for f in r['figuras'])}")


if __name__ == "__main__":
    main()
