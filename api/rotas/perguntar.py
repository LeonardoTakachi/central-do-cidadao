"""POST /perguntar - pergunta em texto livre para o agente de IA (Prompt and AI)."""
from fastapi import APIRouter
from pydantic import BaseModel, Field

import modulos  # noqa: F401
from agente import AVISO_DADOS, responder
from ferramentas import registrar_fonte
from lista_encadeada import ListaEncadeada
from privacidade import AVISO, limpar
from rotas import servicos as rota_servicos
from rotas import vagas as rota_vagas

router = APIRouter(prefix="/perguntar", tags=["Agente de IA"])


# As ferramentas do agente leem o estado ao vivo da API (vagas e cadastro em memória),
# sempre dentro da trava de cada rota.
def _vagas_da_api():
    with rota_vagas._trava:
        ocupadas = rota_vagas._estado["ocupadas"]
        return list(ocupadas) if ocupadas is not None else None


def _servicos_da_api() -> ListaEncadeada:
    copia = ListaEncadeada()
    with rota_servicos.TRAVA:
        for s in rota_servicos.LISTA:
            copia.inserir_no_fim(s)
    return copia


registrar_fonte("vagas", _vagas_da_api)
registrar_fonte("servicos", _servicos_da_api)


class Pergunta(BaseModel):
    mensagem: str = Field("", max_length=2000, examples=["Perdi meu RG. O que preciso levar?"])


class RespostaAgente(BaseModel):
    resposta: str
    fichas: list[str]
    modo: str = Field(description="llm (Groq), offline (sem chave) ou regras (sem IA)")
    origem: str = Field(description="De onde veio a resposta: fichas Aurora (fictício), "
                                    "gov.br/Procon (real), sensores, simulação, regras do assistente...")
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
