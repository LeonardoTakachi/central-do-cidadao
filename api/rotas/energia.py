"""
/energia - simulador do banho e assistente de energia (Energias Renováveis e Sustentáveis).

Usa a calculadora e o assistente do trabalho sem mudar nada. Só recebe minutos de banho e
número de pessoas: nenhum dado pessoal. O estado da conversa (/energia/conversar) volta para
quem chamou e é reenviado na próxima mensagem; a API não guarda nada.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import modulos  # noqa: F401
from assistente_energia import responder
from calculadora_energia import estimar_para_usuario
from privacidade import limpar

router = APIRouter(prefix="/energia", tags=["Energia"])

AVISO = ("Estimativa com premissas de São Paulo (Enel SP), não é conta real. "
         "Confira a Tarifa Social de Energia Elétrica com a sua distribuidora.")


class Simulacao(BaseModel):
    minutos: float = Field(..., ge=1, le=60, examples=[12])
    pessoas: int = Field(..., ge=1, le=15, examples=[4])


class Conversa(BaseModel):
    mensagem: str = Field("", max_length=2000, examples=["banho de 12 minutos, somos 4"])
    estado: dict = Field(default_factory=dict, description="Devolvido pela resposta anterior")


@router.post("/simular")
def simular(s: Simulacao):
    """Gasto do chuveiro por mês e economia com banho de 5 minutos (A) ou aquecedor solar (B)."""
    try:
        r = estimar_para_usuario(s.minutos, s.pessoas)
    except ValueError as erro:
        raise HTTPException(422, str(erro)) from None
    return {**r, "aviso": AVISO}


@router.post("/conversar")
def conversar(c: Conversa):
    """Conversa com o assistente de energia do trabalho (menu, cálculo, solar, tarifa social)."""
    texto, tipos = limpar(c.mensagem)
    estado = {k: v for k, v in c.estado.items() if k in ("minutos", "pessoas", "aguardando")}
    resposta, novo_estado = responder(texto, estado)
    return {"resposta": resposta, "estado": novo_estado, "dados_removidos": tipos}
