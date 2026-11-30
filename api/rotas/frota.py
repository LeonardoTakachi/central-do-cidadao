"""/frota - distribuição e redistribuição dos ônibus (Modelagem Matemática e Computacional)."""
from fastapi import APIRouter

import modulos  # noqa: F401
import frota as modelo

router = APIRouter(prefix="/frota", tags=["Frota de ônibus"])


@router.get("")
def resumo():
    """Frota atual (sistema linear), necessidade pela demanda e proposta (transformação linear)."""
    return modelo.resumo()


@router.get("/diagnostico")
def diagnostico():
    """Etapa 1: postos, determinante e classificação do sistema (Rouché-Capelli)."""
    info = modelo.analisar_sistema()
    atual = modelo.distribuicao_atual()
    M = modelo.matriz_redistribuicao(atual)
    return {
        "posto_A": info["posto_A"], "posto_Ab": info["posto_Ab"], "det": round(info["det"], 6),
        "tipo": info["tipo"], "solucao": dict(zip(modelo.REGIOES, atual.tolist())),
        "satisfaz_registros": modelo.verificar(atual),
        "preserva_total": modelo.preserva_total(M), "nao_negativa": modelo.nao_negativa(M),
    }
