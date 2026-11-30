"""
/servicos - cadastro de serviços da Central (Data Structures and Algorithms).

Os registros ficam na ListaEncadeada do trabalho (não em lista nativa do Python).
A pesquisa e a ordenação usam os algoritmos implementados à mão (pesquisa linear e Merge Sort).
O cadastro fica em memória: reiniciar a API volta para os 8 exemplos fictícios.
"""
import threading

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

import modulos  # noqa: F401
from algoritmos import ATRIBUTOS_PESQUISA, CRITERIOS_ORDENACAO, ordenar, pesquisar
from dados_exemplo import gerar_servicos_exemplo
from lista_encadeada import ListaEncadeada
from privacidade import limpar_campos
from servico import CATEGORIAS, Servico

router = APIRouter(prefix="/servicos", tags=["Cadastro de serviços"])

LISTA = ListaEncadeada()
TRAVA = threading.Lock()  # duas requisições ao mesmo tempo não podem religar os nós juntas
CAMPOS_TEXTO = ["titulo", "descricao", "publico_alvo", "canal", "horario"]


def carregar_exemplos():
    with TRAVA:
        LISTA.limpar()
        for s in gerar_servicos_exemplo():
            LISTA.inserir_no_fim(s)


carregar_exemplos()


def _dict(s: Servico) -> dict:
    return {"id": s.id, "titulo": s.titulo, "categoria": s.categoria, "descricao": s.descricao,
            "publico_alvo": s.publico_alvo, "canal": s.canal, "horario": s.horario}


def _validar_categoria(valor):
    if valor is not None and valor not in CATEGORIAS:
        raise ValueError(f"categoria deve ser uma de: {', '.join(CATEGORIAS)}")
    return valor


class ServicoNovo(BaseModel):
    id: int = Field(..., gt=0, examples=[120])
    titulo: str = Field(..., min_length=1, max_length=120, examples=["Cartão SUS"])
    categoria: str = Field(..., examples=["Saúde"])
    descricao: str = Field(..., min_length=1, max_length=500)
    publico_alvo: str = Field(..., min_length=1, max_length=120)
    canal: str = Field(..., min_length=1, max_length=200)
    horario: str = Field("", max_length=120)

    _cat = field_validator("categoria")(_validar_categoria)

    @field_validator("titulo", "descricao", "publico_alvo", "canal")
    @classmethod
    def nao_vazio(cls, v: str):
        if not v.strip():
            raise ValueError("campo obrigatório não pode ficar em branco")
        return v.strip()


class ServicoAtualizacao(BaseModel):
    titulo: str | None = Field(None, min_length=1, max_length=120)
    categoria: str | None = None
    descricao: str | None = Field(None, min_length=1, max_length=500)
    publico_alvo: str | None = Field(None, min_length=1, max_length=120)
    canal: str | None = Field(None, min_length=1, max_length=200)
    horario: str | None = Field(None, max_length=120)

    _cat = field_validator("categoria")(_validar_categoria)


@router.get("")
def listar(
    campo: str | None = Query(None, description=f"Pesquisar em: {', '.join(ATRIBUTOS_PESQUISA)}"),
    termo: str | None = Query(None, description="Texto procurado (ignora acentos e maiúsculas)"),
    ordenar_por: str = Query("id", description=f"Ordenar por: {', '.join(CRITERIOS_ORDENACAO)}"),
    crescente: bool = True,
):
    """Lista os serviços, com pesquisa opcional e ordenação por Merge Sort."""
    if ordenar_por not in CRITERIOS_ORDENACAO:
        raise HTTPException(422, f"ordenar_por deve ser um de: {', '.join(CRITERIOS_ORDENACAO)}")
    with TRAVA:
        if campo or termo:
            if campo not in ATRIBUTOS_PESQUISA or not termo:
                raise HTTPException(422, f"Para pesquisar, informe campo ({', '.join(ATRIBUTOS_PESQUISA)}) e termo.")
            resultado = pesquisar(LISTA, campo, termo)  # nova lista encadeada
        else:
            resultado = ListaEncadeada()
            for s in LISTA:
                resultado.inserir_no_fim(s)  # cópia: ordenar não muda a ordem do cadastro
        ordenar(resultado, ordenar_por, crescente)
        itens = [_dict(s) for s in resultado]
    return {"total": len(itens), "servicos": itens}


@router.get("/categorias")
def categorias():
    return {"categorias": list(CATEGORIAS)}


@router.get("/{id_servico}")
def consultar(id_servico: int):
    with TRAVA:
        s = LISTA.buscar_por_id(id_servico)
    if s is None:
        raise HTTPException(404, "Serviço não encontrado.")
    return _dict(s)


@router.post("", status_code=201)
def cadastrar(novo: ServicoNovo):
    dados, tipos = limpar_campos(novo.model_dump(), CAMPOS_TEXTO)
    s = Servico(dados["id"], dados["titulo"], dados["categoria"], dados["descricao"],
                dados["publico_alvo"], dados["canal"], dados["horario"])
    with TRAVA:
        if not LISTA.inserir_no_fim(s):
            raise HTTPException(409, f"Já existe um serviço com o ID {novo.id}.")
    return {**_dict(s), "dados_removidos": tipos}


@router.put("/{id_servico}")
def atualizar(id_servico: int, mudancas: ServicoAtualizacao):
    """Atualiza só os campos enviados. O ID não muda."""
    novos = {k: v for k, v in mudancas.model_dump().items() if v is not None}
    if not novos:
        raise HTTPException(422, "Envie pelo menos um campo para atualizar.")
    novos, tipos = limpar_campos(novos, CAMPOS_TEXTO)
    with TRAVA:
        if not LISTA.atualizar(id_servico, **novos):
            raise HTTPException(404, "Serviço não encontrado.")
        s = LISTA.buscar_por_id(id_servico)
    return {**_dict(s), "dados_removidos": tipos}


@router.delete("/{id_servico}")
def excluir(id_servico: int):
    with TRAVA:
        removido = LISTA.remover(id_servico)
    if removido is None:
        raise HTTPException(404, "Serviço não encontrado.")
    return {"removido": _dict(removido)}
