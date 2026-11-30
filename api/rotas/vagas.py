"""
/vagas - status do estacionamento (Computer Organization and Architecture).

A Pico envia o estado dos sensores (Fase 4, por uma ponte que lê a Serial). Enquanto não
chega nenhum envio, a rota avisa que ainda não há dados. Só guarda o último estado, em memória.
Se a variável de ambiente VAGAS_TOKEN estiver definida, o POST exige o cabeçalho X-Token igual.
"""
import os
import threading
from datetime import datetime, timezone

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

import modulos  # noqa: F401
import logica

router = APIRouter(prefix="/vagas", tags=["Estacionamento"])

NOMES = ["Vaga 1", "Vaga 2", "Vaga 3 (PCD)"]
_estado = {"ocupadas": None, "atualizado_em": None}
_trava = threading.Lock()


class Leitura(BaseModel):
    ocupadas: list[bool] = Field(..., min_length=3, max_length=3, examples=[[False, True, False]],
                                 description="true = vaga ocupada; a 3ª é a vaga PCD")


def _montar(ocupadas, atualizado_em):
    livres = logica.contar_livres(ocupadas)
    l1, l2 = logica.textos_display(livres)
    return {
        "sem_dados": False,
        "vagas": [{"nome": n, "ocupada": o, "pcd": i == logica.INDICE_PCD}
                  for i, (n, o) in enumerate(zip(NOMES, ocupadas))],
        "livres": livres,
        "total": len(ocupadas),
        "pcd_livre": not ocupadas[logica.INDICE_PCD],
        "lotado": livres == 0,
        "cancela": "aberta" if livres else "fechada",
        "display": [l1, l2],
        "atualizado_em": atualizado_em,
    }


@router.get("")
def status():
    """Último estado recebido da Pico."""
    with _trava:
        ocupadas, quando = _estado["ocupadas"], _estado["atualizado_em"]
    if ocupadas is None:
        return {"sem_dados": True, "mensagem": "Ainda não recebemos dados dos sensores."}
    return _montar(ocupadas, quando)


@router.post("")
def receber(leitura: Leitura, x_token: str | None = Header(None)):
    """Recebe a leitura dos 3 sensores (enviada pela ponte da Pico)."""
    token = os.environ.get("VAGAS_TOKEN")
    if token and x_token != token:
        raise HTTPException(401, "Token inválido.")
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _trava:
        _estado["ocupadas"], _estado["atualizado_em"] = list(leitura.ocupadas), agora
    return _montar(leitura.ocupadas, agora)
