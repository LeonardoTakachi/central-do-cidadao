"""
/buscar - busca por pontuação nas orientações ao consumidor (Pensamento Computacional).

Usa as classes originais BaseConhecimento e Orientacao, com as mesmas regras do trabalho:
+3 por palavra-chave, +1 por palavra (4+ letras) no título; ALTA com 6+, MÉDIA com 3 a 5.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import modulos  # noqa: F401
from assistente import LIMITE_MEDIA, MAX_ALTERNATIVAS, Assistente
from base_conhecimento import BaseConhecimento
from privacidade import AVISO, limpar

router = APIRouter(prefix="/buscar", tags=["Busca por regras"])

BASE = BaseConhecimento("data/base_conhecimento.json")
BASE.carregar()

AVISO_OFICIAL = "Este assistente não é um canal oficial."


class Busca(BaseModel):
    pergunta: str = Field(..., max_length=500, examples=["Caí num golpe do Pix, o que faço?"])


def _orientacao(o) -> dict:
    return {"id": o.id, "categoria": o.categoria, "titulo": o.titulo, "resposta": o.resposta,
            "documentos": o.documentos, "onde": o.onde, "fonte": o.fonte,
            "verificado_em": o.verificado_em}


@router.post("")
def buscar(b: Busca):
    """Melhor orientação + até 2 alternativas, com o nível de confiança."""
    # Regra original do trabalho: pergunta com '@' ou 8+ dígitos é recusada e não é processada.
    if Assistente.contem_dado_pessoal(b.pergunta):
        return {"encontrou": False, "recusado": True, "mensagem": AVISO,
                "dados_removidos": limpar(b.pergunta)[1], "aviso": AVISO_OFICIAL}
    pergunta = b.pergunta.strip()
    if len(pergunta) < 3:
        return {"encontrou": False, "recusado": False,
                "mensagem": "Escreva sua dúvida com um pouco mais de detalhes.", "aviso": AVISO_OFICIAL}
    validos = [(p, o) for p, o in BASE.buscar(pergunta) if p >= LIMITE_MEDIA]
    if not validos:
        return {"encontrou": False, "recusado": False,
                "mensagem": "Não encontrei uma orientação para essa dúvida. Tente outras palavras "
                            "ou navegue pelas categorias.",
                "categorias": BASE.categorias(), "aviso": AVISO_OFICIAL}
    pontos, melhor = validos[0]
    return {
        "encontrou": True,
        "recusado": False,
        "confianca": Assistente.confianca(pontos),
        "pontos": pontos,
        "orientacao": _orientacao(melhor),
        "alternativas": [{"id": o.id, "titulo": o.titulo, "pontos": p}
                         for p, o in validos[1:1 + MAX_ALTERNATIVAS]],
        "aviso": AVISO_OFICIAL,
    }


@router.get("/categorias")
def categorias():
    """Lista as categorias da base, para a navegação por menu."""
    return {"categorias": BASE.categorias()}


@router.get("/categorias/{categoria}")
def por_categoria(categoria: str):
    """Orientações de uma categoria (o nome precisa ser igual ao de /buscar/categorias)."""
    itens = BASE.por_categoria(categoria)
    if not itens:
        raise HTTPException(404, f"Categoria não encontrada. Use uma destas: {', '.join(BASE.categorias())}")
    return {"categoria": categoria, "orientacoes": [_orientacao(o) for o in itens]}


@router.get("/orientacoes/{id_orientacao}")
def orientacao(id_orientacao: int):
    for o in BASE.orientacoes:
        if o.id == id_orientacao:
            return _orientacao(o)
    raise HTTPException(404, "Orientação não encontrada.")
