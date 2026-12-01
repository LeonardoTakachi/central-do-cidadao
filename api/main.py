"""
main.py - API única da Central do Cidadão Inteligente (Fase 1).

Liga o totem e o painel aos módulos dos 8 trabalhos. Cada rota só chama funções que já
existem nas pastas dos trabalhos; a lógica continua lá.

Rodar (dentro da pasta api/):
    uvicorn main:app --reload
Documentação interativa: http://127.0.0.1:8000/docs

Ao iniciar, a API carrega o arquivo .env da raiz do projeto (GROQ_API_KEY, VAGAS_TOKEN...).
Sem .env, ou sem a chave, o agente responde no modo offline, como antes. Variável já definida
no terminal tem prioridade sobre o .env.
"""
import logging
from pathlib import Path

from dotenv import load_dotenv

ARQUIVO_ENV = Path(__file__).resolve().parent.parent / ".env"


def carregar_env(arquivo: Path = ARQUIVO_ENV) -> bool:
    """Carrega o .env sem sobrescrever o que já está no ambiente. Devolve se o arquivo existia."""
    return load_dotenv(arquivo, override=False) if arquivo.is_file() else False


carregar_env()  # antes de importar as rotas: o agente lê a GROQ_API_KEY ao ser importado

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

import modulos  # noqa: F401,E402  (põe as pastas dos trabalhos no caminho)
import agente as modulo_agente  # noqa: E402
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
            "agente": "com IA (Groq)" if modulo_agente.LLM is not None else "modo offline (sem GROQ_API_KEY)",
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
