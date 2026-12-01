"""
main.py - API única da Central do Cidadão Inteligente (Fase 1).

Liga o totem e o painel aos módulos dos 8 trabalhos. Cada rota só chama funções que já
existem nas pastas dos trabalhos; a lógica continua lá.

Rodar (dentro da pasta api/):
    uvicorn main:app --reload
Documentação interativa: http://127.0.0.1:8000/docs
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

import modulos  # noqa: F401
from rotas import atendimentos, buscar, energia, frota, indicadores, perguntar, regras, servicos, vagas

log = logging.getLogger("central")

app = FastAPI(
    title="Central do Cidadão Inteligente — API",
    version="0.1.0",
    description=(
        "API que liga o totem e o painel aos módulos da Global Solution 2026.2. "
        "Protótipo educacional: não é canal oficial. Nenhuma rota pede, guarda ou registra "
        "dados pessoais; textos passam por um filtro que oculta CPF, RG, telefone, e-mail e endereço."
    ),
)

for modulo in (perguntar, buscar, servicos, regras, energia, frota, vagas, indicadores, atendimentos):
    app.include_router(modulo.router)


@app.get("/", tags=["Geral"])
def inicio():
    """Saúde da API e lista das rotas."""
    return {"servico": "Central do Cidadão Inteligente", "status": "ok", "documentacao": "/docs",
            "rotas": sorted(p for p in app.openapi()["paths"] if p != "/")}


@app.exception_handler(RequestValidationError)
async def erro_validacao(request: Request, exc: RequestValidationError):
    """Erros de entrada em português simples, sem ecoar o que foi enviado (pode ter dado pessoal)."""
    problemas = []
    for e in exc.errors():
        campo = ".".join(str(p) for p in e.get("loc", []) if p not in ("body", "query", "path"))
        problemas.append({"campo": campo or "(corpo)", "problema": e.get("msg", "valor inválido")})
    return JSONResponse(status_code=422, content={"detail": "Dados inválidos.", "problemas": problemas})


@app.exception_handler(Exception)
async def erro_inesperado(request: Request, exc: Exception):
    """Nunca mostra traceback para quem chamou; registra só o tipo do erro e a rota."""
    log.error("erro em %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return JSONResponse(status_code=500,
                        content={"detail": "Algo deu errado do nosso lado. Tente de novo em instantes."})
