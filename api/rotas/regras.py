"""GET /regras/voto - "Meu voto é obrigatório?" (Computer Science: P = A, O = B·C'·D)."""
from fastapi import APIRouter, HTTPException, Query

import modulos  # noqa: F401
from voto import EntradaInvalida, situacao_voto, tabela_verdade

router = APIRouter(prefix="/regras", tags=["Regras de decisão"])


@router.get("/voto")
def voto(idade: str = Query(..., description="Idade em anos (só números)", examples=["17"]),
         alfabetizado: bool = True):
    """
    Converte a idade nas variáveis A, B, C e D e aplica o circuito simplificado.
    A idade não é guardada. Idade inválida recebe erro 422 com mensagem simples.
    """
    try:
        return situacao_voto(idade, alfabetizado)
    except EntradaInvalida as erro:
        raise HTTPException(422, str(erro)) from None


@router.get("/voto/tabela-verdade")
def tabela():
    """As 16 combinações de A, B, C e D. P e O vazios = combinação impossível."""
    return {"linhas": [{"m": n, "A": a, "B": b, "C": c, "D": d, "P": p, "O": o}
                       for n, a, b, c, d, p, o in tabela_verdade()]}
