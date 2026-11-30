"""
Testes do modo com IA das ferramentas (Fase 2) com um LLM falso: só a ferramenta do domínio,
no máximo 1 chamada, argumentos validados por código e plano B em qualquer problema.
"""
import os
import sys
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage

os.environ.pop("GROQ_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agente  # noqa: E402
import ferramentas as f  # noqa: E402


class LLMFalso:
    """Devolve as mensagens do roteiro, em ordem, e registra o que recebeu."""

    def __init__(self, *roteiro):
        self.roteiro = list(roteiro)
        self.ferramentas = []
        self.opcoes = []
        self.mensagens = []

    def bind_tools(self, tools, **kwargs):
        self.ferramentas.append([t.__name__ for t in tools])
        self.opcoes.append(kwargs)
        return self

    def invoke(self, mensagens):
        self.mensagens.append(list(mensagens))
        item = self.roteiro.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def chamada(nome, **args):
    return AIMessage(content="", tool_calls=[{"name": nome, "args": args, "id": "c1"}])


def usar(monkeypatch, *roteiro):
    llm = LLMFalso(*roteiro)
    monkeypatch.setattr(agente, "LLM", llm)
    return llm


# ---------------------------------------------------------------- caminho feliz
def test_voto_com_llm_so_a_ferramenta_do_dominio(monkeypatch):
    llm = usar(monkeypatch, chamada("situacao_voto", idade=17),
               AIMessage(content="Não. Com 17 anos o voto é facultativo. Fonte: Constituição Federal (consultada em 13/11/2026)."))
    r = agente.responder("Votar é obrigatório para quem tem 17 anos?")
    assert r["modo"] == "llm" and r["fichas"] == ["FC-03"] and r["plano_b"] == ""
    assert llm.ferramentas == [["situacao_voto"], ["situacao_voto"]]  # só a do domínio
    assert llm.opcoes[1] == {"tool_choice": "none"}                    # 2ª chamada não usa ferramenta
    resultado = llm.mensagens[1][-1].content                          # o que o LLM recebeu da ferramenta
    assert "facultativo" in resultado and "150 dias" in resultado
    assert "18 a 69" not in resultado                                  # um só critério de idade
    assert "13/11/2026" in r["resposta"]                               # data real não é trocada no revisar


def test_energia_com_llm(monkeypatch):
    usar(monkeypatch, chamada("simular_energia", minutos=10, pessoas=3),
         AIMessage(content="Cerca de R$ 84 por mês. Fonte: simulação (premissas Enel SP)."))
    r = agente.responder("banho de 10 minutos, somos 3")
    assert r["modo"] == "llm" and "R$ 84" in r["resposta"]


# ---------------------------------------------------------------- plano B
@pytest.mark.parametrize("pergunta,roteiro,motivo", [
    ("posso votar?", [chamada("situacao_voto", idade=18)], "idade que a pessoa não escreveu"),
    ("tenho 17 anos, voto é obrigatório?", [chamada("situacao_voto", idade=71)], "idade que a pessoa não escreveu"),
    ("banho de 10 minutos, quanto gasto?", [chamada("simular_energia", minutos=10, pessoas=4)], "minutos ou pessoas"),
    ("banho de 90 minutos, somos 2", [chamada("simular_energia", minutos=90, pessoas=2)], "a ferramenta recusou"),
    ("tem vaga PCD?", [AIMessage(content="", tool_calls=[
        {"name": "consultar_vagas", "args": {}, "id": "a"},
        {"name": "consultar_vagas", "args": {}, "id": "b"}])], "mais de uma chamada"),
    ("tem vaga PCD?", [chamada("resumo_frota")], "ferramenta diferente"),
    ("tem vaga PCD?", [AIMessage(content="Tem sim, 2 vagas!")], "não chamou a ferramenta"),
    ("tem vaga PCD?", [chamada("consultar_vagas", cor="azul")], "argumento desconhecido"),
    ("Caí num golpe do Pix", [chamada("buscar_consumidor", pergunta="golpe pix cpf 123.456.789-09")], "dado pessoal"),
    ("tem vaga PCD?", [chamada("consultar_vagas"), AIMessage(content="  ")], "resposta vazia"),
])
def test_plano_b_cai_no_modo_sem_ia(monkeypatch, pergunta, roteiro, motivo):
    usar(monkeypatch, *roteiro)
    r = agente.responder(pergunta)
    assert r["modo"] == "regras" and motivo in r["plano_b"] and r["erro_llm"] == ""


def test_plano_b_por_falha_do_llm_registra_erro(monkeypatch):
    usar(monkeypatch, RuntimeError("Rate limit reached: tokens per day (TPD)"))
    r = agente.responder("tem vaga PCD?")
    assert r["modo"] == "regras" and "Ainda não recebemos" in r["resposta"]
    assert "tokens per day" in r["erro_llm"]  # o juiz vê a cota e para


def test_llm_inventando_idade_nao_passa(monkeypatch):
    usar(monkeypatch, chamada("situacao_voto", idade=30))
    r = agente.responder("Sou obrigado a votar?")
    assert "idade" in r["resposta"] and "Com 30 anos" not in r["resposta"]


def test_ferramenta_nao_executa_quando_ha_duas_chamadas(monkeypatch):
    chamadas = []
    monkeypatch.setitem(f.FONTES, "vagas", lambda: chamadas.append(1) or [False, False, False])
    usar(monkeypatch, AIMessage(content="", tool_calls=[
        {"name": "consultar_vagas", "args": {}, "id": "a"}, {"name": "consultar_vagas", "args": {}, "id": "b"}]))
    agente.responder("tem vaga PCD?")
    assert len(chamadas) == 1  # só a do plano B (modo sem IA), nenhuma das duas do LLM


# ---------------------------------------------------------------- rodapé por código
def test_fonte_escrita_pelo_llm_e_trocada_pela_da_ferramenta(monkeypatch):
    usar(monkeypatch, chamada("simular_energia", minutos=10, pessoas=3),
         AIMessage(content="Cerca de R$ 84 por mês.\n\nFonte: simulação (premissas Enel SP) – real."))
    t = agente.responder("banho de 10 minutos, somos 3")["resposta"]
    assert "– real" not in t and t.count("Fonte:") == 1 and "Fonte: simulação (premissas Enel SP)." in t


def test_voto_com_llm_seco_ganha_regra_geral_e_fc03_por_codigo(monkeypatch):
    usar(monkeypatch, chamada("situacao_voto", idade=70), AIMessage(content="Sim."))
    t = agente.responder("Tenho 70 anos, meu voto é obrigatório?")["resposta"]
    assert t.startswith("Sim.") and "dos 18 aos 70 anos" in t and "150 dias" in t and "FC-03" in t
    assert "18 a 69" not in t
