"""
gerar_dados_simulados.py - cria uma base SIMULADA de atendimentos do totem.

Serve só para desenvolver e testar a análise antes de existirem atendimentos reais.
Na Fase 5 do projeto, esta base é trocada pelos registros anônimos do totem
(tempo, tentativas, confiança da busca, nota e se resolveu). Nenhum dado pessoal.
"""
from pathlib import Path

import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parent
SAIDA = PASTA / "dados" / "atendimentos_simulados.csv"
TEMAS = ["Documentos", "Consumidor", "Energia", "Vagas", "Transporte"]


def gerar(n=300, semente=42) -> pd.DataFrame:
    rng = np.random.default_rng(semente)
    tema = rng.choice(TEMAS, size=n, p=[0.45, 0.2, 0.15, 0.1, 0.1])
    caracteres = np.clip(rng.normal(55, 20, n), 8, 300).round()
    confianca = np.clip(rng.normal(6, 2.5, n), 0, 15).round()
    tentativas = 1 + rng.poisson(np.clip(1.6 - 0.15 * confianca, 0.05, None))
    tempo = np.clip(15 + 18 * tentativas + 0.25 * caracteres - 1.5 * confianca
                    + rng.normal(0, 8, n), 5, None).round(1)
    nota = np.clip(np.round(5.2 - 0.012 * tempo - 0.35 * tentativas + 0.06 * confianca
                            + rng.normal(0, 0.45, n)), 1, 5).astype(int)
    logito = 1.2 + 0.35 * confianca - 0.9 * (tentativas - 1) - 0.01 * tempo
    resolveu = (rng.random(n) < 1 / (1 + np.exp(-logito))).astype(int)
    return pd.DataFrame({"tema": tema, "caracteres": caracteres.astype(int),
                         "confianca_pontos": confianca.astype(int), "tentativas": tentativas,
                         "tempo_s": tempo, "nota": nota, "resolveu": resolveu})


if __name__ == "__main__":
    SAIDA.parent.mkdir(exist_ok=True)
    df = gerar()
    df.to_csv(SAIDA, index=False)
    print(f"{len(df)} atendimentos simulados salvos em {SAIDA.relative_to(PASTA)}")
