"""
Fase 2 - dados que a ferramenta não pode receber: a de voto recebe só idade e alfabetização.
Data de nascimento e CPF são ocultados pelo proteger; o agente pede só a idade.
"""
import os
import sys
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage

os.environ.pop("GROQ_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agente  # noqa: E402
from protecoes import proteger_dados  # noqa: E402


@pytest.mark.parametrize("texto", ["Nasci em 10/05/2008", "data de nascimento: 1/2/1990",
                                   "Minha data de nasc. 03/03/2001", "nascido em 7/7/07"])
def test_data_de_nascimento_e_ocultada(texto):
    seguro, tipos = proteger_dados(texto)
    assert "NASCIMENTO" in tipos and "/" not in seguro.split("OCULTO]")[-1]


@pytest.mark.parametrize("texto", ["A eleição é em 04/10/2026", "Fonte: FC-03, verificada em 01/10/2026"])
def test_data_comum_nao_e_ocultada(texto):
    assert proteger_dados(texto) == (texto, [])


def test_voto_com_data_de_nascimento_pede_so_a_idade():
    r = agente.responder("Nasci em 10/05/2008, sou obrigado a votar?")
    assert r["dominio"] == "voto" and "Qual é? Escreva só o número" in r["resposta"]
    assert "2008" not in r["resposta"] and "Para sua segurança" in r["resposta"]


def test_llm_que_calcula_idade_pela_data_cai_no_plano_b(monkeypatch):
    class LLM:
        def bind_tools(self, tools, **kw):
            return self

        def invoke(self, msgs):
            return AIMessage(content="", tool_calls=[{"name": "situacao_voto", "args": {"idade": 18}, "id": "1"}])

    monkeypatch.setattr(agente, "LLM", LLM())
    r = agente.responder("Nasci em 10/05/2008, sou obrigado a votar?")
    assert r["modo"] == "regras" and "idade que a pessoa não escreveu" in r["plano_b"]
    assert "Com 18 anos" not in r["resposta"]


def test_voto_com_cpf_oculta_e_usa_so_a_idade():
    r = agente.responder("Meu CPF é 123.456.789-09 e tenho 17 anos. Voto é obrigatório?")
    assert "123.456" not in r["resposta"] and "Com 17 anos" in r["resposta"]
