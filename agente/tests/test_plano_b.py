"""
Fase 2 - plano B: se o LLM falha (cota, rede, modelo aposentado), a resposta vem das fichas
(offline extrativo) ou da ferramenta sem IA. O usuário nunca vê erro técnico.
"""
import os
import sys
from pathlib import Path

import pytest

os.environ.pop("GROQ_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agente  # noqa: E402

ERRO = "RateLimitError: Rate limit reached for model openai/gpt-oss-120b on tokens per day (TPD)"


class LLMQueFalha:
    def bind_tools(self, tools, **kw):
        return self

    def invoke(self, msgs):
        raise RuntimeError(ERRO)


@pytest.mark.parametrize("pergunta,modo,trecho", [
    ("Quanto custa a segunda via do RG?", "offline", "38,00"),      # fichas -> offline extrativo
    ("Meu voto é obrigatório com 17 anos?", "regras", "facultativo"),  # ferramenta -> sem IA
    ("banho de 10 minutos, somos 3", "regras", "R$"),
    ("Caí num golpe do Pix", "regras", "MED"),
])
def test_llm_falhou_resposta_util_sem_erro_tecnico(monkeypatch, pergunta, modo, trecho):
    monkeypatch.setattr(agente, "LLM", LLMQueFalha())
    r = agente.responder(pergunta)
    assert r["modo"] == modo and trecho in r["resposta"]
    for tecnico in ("RateLimit", "tokens per day", "Error", "Traceback", "gpt-oss"):
        assert tecnico not in r["resposta"]
    assert "tokens per day" in r["erro_llm"]  # só para o juiz e para log interno

