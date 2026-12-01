"""Testes da checagem de polaridade por código (Fase 2): voto pela ferramenta, fichas conservador."""
import os
import sys
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage

os.environ.pop("GROQ_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agente  # noqa: E402
from polaridade import abertura_voto, corrigir_abertura, pergunta_sim_nao  # noqa: E402


@pytest.mark.parametrize("pergunta,sim_nao", [
    ("Vocês atendem aos sábados?", True), ("Tenho que levar BO?", True),
    ("Tenho 55 anos. Por quanto tempo vale a CNH?", False), ("Como faço o CPF?", False),
    ("O que preciso levar?", False), ("Preciso de intérprete. Como faço?", False)])
def test_pergunta_sim_nao(pergunta, sim_nao):
    assert pergunta_sim_nao(pergunta) == sim_nao


@pytest.mark.parametrize("pergunta,codigo,certa", [
    ("Meu voto é obrigatório com 17 anos?", "facultativo", "Não."),
    ("Sou obrigado a votar com 30 anos?", "obrigatorio", "Sim."),
    ("Posso votar com 17 anos?", "facultativo", "Sim."),   # pode votar, embora não seja obrigado
    ("Posso votar com 15 anos?", "nao_pode", "Não."),
    ("Tenho 17 anos, e o voto?", "facultativo", ""),        # não é pergunta de sim ou não
])
def test_abertura_voto_depende_da_pergunta(pergunta, codigo, certa):
    assert abertura_voto(pergunta, codigo) == certa


def test_corrigir_abertura():
    assert corrigir_abertura("Voto facultativo.", "Não.") == "Não. Voto facultativo."
    assert corrigir_abertura("Sim, é facultativo.", "Não.") == "Não. É facultativo."
    assert corrigir_abertura("Não. Facultativo.", "Não.") == "Não. Facultativo."
    assert corrigir_abertura("Facultativo.", "") == "Facultativo."


def test_voto_offline_posso_votar_e_sim():
    assert agente.responder("Posso votar com 17 anos?")["resposta"].startswith("Sim. Com 17 anos")


def _llm(*roteiro):
    class LLM:
        def __init__(self):
            self.r = list(roteiro)

        def bind_tools(self, tools, **kw):
            return self

        def invoke(self, msgs):
            return self.r.pop(0)
    return LLM()


def test_voto_com_llm_ganha_o_nao_por_codigo(monkeypatch):
    monkeypatch.setattr(agente, "LLM", _llm(
        AIMessage(content="", tool_calls=[{"name": "situacao_voto", "args": {"idade": 17}, "id": "1"}]),
        AIMessage(content="Voto facultativo.")))
    assert agente.responder("Votar é obrigatório para quem tem 17 anos?")["resposta"].startswith("Não. Voto facultativo.")


@pytest.mark.parametrize("pergunta,errada", [
    ("A Central atende no sábado?", "Sim, atendemos no sábado das 8h às 12h."),
    ("Preciso agendar para tirar o CPF?", "Sim, o agendamento é obrigatório."),
])
def test_fichas_polaridade_contraria_cai_no_offline(monkeypatch, pergunta, errada):
    monkeypatch.setattr(agente, "LLM", _llm(AIMessage(content=errada)))
    r = agente.responder(pergunta)
    assert r["modo"] == "offline" and r["plano_b"] == "polaridade" and errada not in r["resposta"]


def test_fichas_polaridade_certa_ou_incerta_nao_mexe(monkeypatch):
    monkeypatch.setattr(agente, "LLM", _llm(AIMessage(content="Não. O atendimento é de segunda a sexta, das 8h às 17h.")))
    assert agente.responder("A Central atende no sábado?")["modo"] == "llm"
    monkeypatch.setattr(agente, "LLM", _llm(AIMessage(content="Sim, leve a certidão de nascimento.")))
    assert agente.responder("Preciso levar certidão para o RG?")["modo"] == "llm"  # ficha incerta: não mexe


# ---------------------------------------------------------------- vagas e abertura das fichas (rodada 5)
from polaridade import abertura_da_ficha, abertura_vagas, polaridade_da_ficha  # noqa: E402

LIVRE_2 = {"sem_dados": False, "lotado": False, "pcd_livre": True, "livres": 2, "total": 3}
CHEIO = {"sem_dados": False, "lotado": True, "pcd_livre": False, "livres": 0, "total": 3}


@pytest.mark.parametrize("pergunta,r,certa", [
    ("O estacionamento está cheio?", LIVRE_2, "Não."),
    ("O estacionamento está cheio?", CHEIO, "Sim."),
    ("Ainda tem vaga?", CHEIO, "Não."),
    ("A vaga de deficiente PCD está livre?", LIVRE_2, "Sim."),
    ("A PCD está ocupada?", LIVRE_2, "Não."),
    ("Quantas vagas livres tem?", LIVRE_2, ""),         # não é de sim ou não
    ("Tem vaga?", {"sem_dados": True}, ""),
])
def test_abertura_vagas(pergunta, r, certa):
    assert abertura_vagas(pergunta, r) == certa


def test_polaridade_do_custo():
    assert polaridade_da_ficha("A transferência do título é cobrada?", ["FC-03"]) == "nao"
    assert polaridade_da_ficha("Pago alguma coisa pela identidade?", ["FC-01"]) == ""  # 1ª grátis, 2ª paga


def test_abertura_da_ficha_so_acrescenta_quando_falta_e_e_clara():
    assert abertura_da_ficha("A transferência do título é cobrada?", "É gratuita.", ["FC-03"]).startswith("Não.")
    assert abertura_da_ficha("A transferência do título é cobrada?", "Não, é gratuita.", ["FC-03"]) == "Não, é gratuita."
    assert abertura_da_ficha("Quanto custa a transferência do título?", "É gratuita.", ["FC-03"]) == "É gratuita."
    assert abertura_da_ficha("Vou mandar meus dados", "Não posso receber.", ["FC-07"]) == "Não posso receber."
