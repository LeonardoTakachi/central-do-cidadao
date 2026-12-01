"""
Fixtures das telas (Fase 3). A API é "simulada" sem servidor: o cliente HTTP do totem e do
painel é trocado por um TestClient da própria API (FastAPI em memória). Sem GROQ_API_KEY,
o agente roda no modo offline; o banco de atendimentos e o catálogo vão para uma pasta temporária.
"""
import os
import sys
from pathlib import Path

import pytest

os.environ["GROQ_API_KEY"] = ""  # vazio: o .env da raiz não sobrescreve, e o agente fica offline
os.environ["VAGAS_TOKEN"] = ""
WEB = Path(__file__).resolve().parents[1]
RAIZ = WEB.parent
for pasta in (WEB, RAIZ / "api"):
    if str(pasta) not in sys.path:
        sys.path.insert(0, str(pasta))

from fastapi.testclient import TestClient  # noqa: E402

import cliente  # noqa: E402
from main import app  # noqa: E402
from rotas import atendimentos as rota_atendimentos  # noqa: E402
from rotas import servicos as rota_servicos  # noqa: E402
from rotas import vagas as rota_vagas  # noqa: E402


@pytest.fixture(autouse=True)
def cache_limpo():
    import streamlit as st
    st.cache_data.clear()  # o cache vive no processo: um teste não pode ver o dado do outro


@pytest.fixture
def api(tmp_path, monkeypatch):
    """A API em memória, com estado limpo. Devolve um TestClient para conferir o que foi gravado."""
    monkeypatch.setattr(rota_atendimentos, "ARQUIVO_BANCO", tmp_path / "central.sqlite3")
    monkeypatch.setattr(rota_servicos, "ARQUIVO_CATALOGO", tmp_path / "catalogo_servicos.json")
    rota_servicos.carregar_exemplos()
    rota_vagas._estado.update(ocupadas=None, atualizado_em=None)
    monkeypatch.setattr(cliente, "_http", lambda: TestClient(app))
    return TestClient(app)


@pytest.fixture
def api_fora_do_ar(monkeypatch):
    import httpx

    def falha():
        raise httpx.ConnectError("sem conexão")
    monkeypatch.setattr(cliente, "_http", falha)
