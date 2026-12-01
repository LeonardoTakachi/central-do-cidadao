"""
/atendimentos - registro anônimo dos atendimentos do totem (Fase 3).

Guarda só: tema, tempo (s), tentativas, se resolveu, confiança (pontos da busca, quando houver)
e nota de 1 a 5, com a data no formato AAAA-MM-DD. Nada de texto de mensagem, IP, hora exata
ou identificador de pessoa. Campos extras são recusados (extra="forbid"): não há como mandar
texto livre por esta rota.

Banco: SQLite em dados/central.sqlite3 (fica no .gitignore). O painel e a Fase 5 leem a
exportação em CSV, com as mesmas colunas da base simulada de indicadores/.
"""
import csv
import io
import sqlite3
import threading
from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/atendimentos", tags=["Atendimentos anônimos"])

TEMAS = ("Documentos", "Consumidor", "Energia", "Vagas", "Transporte", "Voto")
COLUNAS = ["data", "tema", "confianca_pontos", "tentativas", "tempo_s", "nota", "resolveu"]

# Os testes apontam esta variável para uma pasta temporária (não sujam o repositório).
ARQUIVO_BANCO = Path(__file__).resolve().parents[2] / "dados" / "central.sqlite3"
_trava = threading.Lock()


class Atendimento(BaseModel):
    """Um atendimento do totem, sem nada que identifique a pessoa."""
    model_config = ConfigDict(extra="forbid")  # campo a mais (ex.: "mensagem") -> 422

    tema: Literal[TEMAS] = Field(..., examples=["Documentos"])
    tempo_s: float = Field(..., ge=0, le=3600, description="Da primeira pergunta até a nota, em segundos")
    tentativas: int = Field(..., ge=1, le=50, description="Quantas perguntas a pessoa fez")
    resolveu: bool = Field(..., description="A pessoa disse que a dúvida foi resolvida")
    confianca: int | None = Field(None, ge=0, le=30, description="Pontos da busca (Consumidor), se houver")
    nota: int = Field(..., ge=1, le=5, description="Facilidade de uso, de 1 a 5")


def _conectar() -> sqlite3.Connection:
    ARQUIVO_BANCO.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ARQUIVO_BANCO)
    con.execute("""CREATE TABLE IF NOT EXISTS atendimentos (
        data TEXT NOT NULL, tema TEXT NOT NULL, confianca_pontos INTEGER,
        tentativas INTEGER NOT NULL, tempo_s REAL NOT NULL, nota INTEGER NOT NULL,
        resolveu INTEGER NOT NULL)""")
    return con


def tabela() -> pd.DataFrame:
    """Todos os atendimentos, nas colunas da base simulada (mais a data)."""
    with _trava, _conectar() as con:
        return pd.read_sql_query(f"SELECT {', '.join(COLUNAS)} FROM atendimentos", con)


@router.post("", status_code=201)
def registrar(a: Atendimento):
    """Registra um atendimento anônimo. Não devolve o que foi enviado."""
    with _trava, _conectar() as con:
        con.execute("INSERT INTO atendimentos VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (date.today().isoformat(), a.tema, a.confianca, a.tentativas,
                     round(a.tempo_s, 1), a.nota, int(a.resolveu)))
        total = con.execute("SELECT COUNT(*) FROM atendimentos").fetchone()[0]
    return {"registrado": True, "total": total}


@router.get("/exportar.csv")
def exportar():
    """Os atendimentos em CSV (para o painel e para a análise da Fase 5)."""
    df = tabela()
    saida = io.StringIO()
    df.to_csv(saida, index=False, quoting=csv.QUOTE_MINIMAL)
    return Response(saida.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=atendimentos.csv"})
