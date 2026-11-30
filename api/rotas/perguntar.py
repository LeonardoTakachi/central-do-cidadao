"""POST /perguntar - pergunta em texto livre para o agente de IA (Prompt and AI)."""
from fastapi import APIRouter
from pydantic import BaseModel, Field

import modulos  # noqa: F401
from agente import AVISO_DADOS, responder
from privacidade import AVISO, limpar

router = APIRouter(prefix="/perguntar", tags=["Agente de IA"])


class Pergunta(BaseModel):
    mensagem: str = Field("", max_length=2000, examples=["Perdi meu RG. O que preciso levar?"])


class RespostaAgente(BaseModel):
    resposta: str
    fichas: list[str]
    modo: str = Field(description="llm (Groq), offline (sem chave) ou regras (sem IA)")
    dados_removidos: list[str]


@router.post("", response_model=RespostaAgente)
def perguntar(p: Pergunta):
    """
    Envia a pergunta ao agente (LangGraph). O texto passa antes pelo filtro de dados
    pessoais. Mensagem vazia, longa ou sem sentido recebe resposta amigável, nunca erro.
    """
    texto, tipos = limpar(p.mensagem)
    r = responder(texto)
    resposta = r["resposta"]
    if tipos and AVISO_DADOS not in resposta:  # o agente já avisou? não repete
        resposta = AVISO + "\n\n" + resposta
    return {**r, "resposta": resposta, "dados_removidos": tipos}
