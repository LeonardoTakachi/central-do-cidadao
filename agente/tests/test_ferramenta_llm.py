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
               AIMessage(content="Não. Para a sua idade, o voto é facultativo."))
    r = agente.responder("Votar é obrigatório para quem tem 17 anos?")
    assert r["modo"] == "llm" and r["fichas"] == ["FC-03"] and r["plano_b"] == ""
    assert llm.ferramentas == [["situacao_voto"], ["situacao_voto"]]  # só a do domínio
    assert llm.opcoes[1] == {"tool_choice": "none"}                    # 2ª chamada não usa ferramenta
    resultado = llm.mensagens[1][-1].content                          # o bloco que o LLM vê
    assert "facultativo" in resultado and "18 a 69" not in resultado  # um só critério de idade
    assert "150 dias" in r["resposta"] and "18 a 69" not in r["resposta"]
    assert "13/11/2026" in r["resposta"]                               # data real não é trocada no revisar


def test_energia_com_llm(monkeypatch):
    usar(monkeypatch, chamada("simular_energia", minutos=10, pessoas=3),
         AIMessage(content="Veja quanto o chuveiro gasta na sua casa."))
    r = agente.responder("banho de 10 minutos, somos 3")
    assert r["modo"] == "llm" and r["resposta"].startswith("Veja quanto o chuveiro gasta na sua casa.")
    assert "kWh" in r["resposta"] and "Aquecedor solar" in r["resposta"]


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
    ("banho de 10 minutos, somos 3", [chamada("simular_energia", minutos=10, pessoas=3), AIMessage(content="  ")],
     "resposta vazia"),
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
         AIMessage(content="Veja a simulação.\n\nFonte: simulação (premissas Enel SP) – real."))
    t = agente.responder("banho de 10 minutos, somos 3")["resposta"]
    assert "– real" not in t and t.count("Fonte:") == 1 and "Fonte: simulação com premissas de São Paulo" in t


def test_voto_com_llm_seco_ganha_regra_geral_e_fc03_por_codigo(monkeypatch):
    usar(monkeypatch, chamada("situacao_voto", idade=70), AIMessage(content="Sim."))
    t = agente.responder("Tenho 70 anos, meu voto é obrigatório?")["resposta"]
    assert t.startswith("Sim.") and "dos 18 aos 70 anos" in t and "150 dias" in t and "FC-03" in t
    assert "18 a 69" not in t


# ---------------------------------------------------------------- bloco por código, frase do LLM
from formatar import responder_com_ferramenta  # noqa: E402


def _depois_da_abertura(texto):
    return texto.split("\n\nAviso:")[0].split("\n\n", 1)[1]


@pytest.mark.parametrize("dominio,pergunta,roteiro", [
    ("energia", "banho de 8 minutos, somos 2", [chamada("simular_energia", minutos=8, pessoas=2)]),
    ("vagas", "como está o estacionamento agora?", [chamada("consultar_vagas")]),
    ("transporte", "como está a frota de ônibus?", [chamada("resumo_frota")]),
])
def test_bloco_e_rodape_iguais_nos_dois_modos(monkeypatch, dominio, pergunta, roteiro):
    monkeypatch.setitem(f.FONTES, "vagas", lambda: [False, True, False])
    usar(monkeypatch, *roteiro, AIMessage(content="Veja o que encontrei."))
    com_ia = agente.responder(pergunta)
    assert com_ia["modo"] == "llm" and com_ia["resposta"].startswith("Veja o que encontrei.")
    sem_ia = responder_com_ferramenta(dominio, pergunta)["resposta"]
    assert _depois_da_abertura(com_ia["resposta"]) == sem_ia.split("\n\n", 1)[1]


@pytest.mark.parametrize("frase,motivo", [
    ("Vocês gastam R$ 45.00 por mês.", "frase do LLM com número"),
    ("Há 2 vagas livres.", "frase do LLM com número"),
    ("Veja. " * 60, "frase do LLM longa demais"),
])
def test_frase_do_llm_nao_pode_ter_numero_nem_ser_longa(monkeypatch, frase, motivo):
    usar(monkeypatch, chamada("simular_energia", minutos=8, pessoas=2), AIMessage(content=frase))
    r = agente.responder("banho de 8 minutos, somos 2")
    assert r["modo"] == "regras" and motivo in r["plano_b"] and "45.00" not in r["resposta"]
    assert "R$ 45,00" in r["resposta"]  # o modo sem IA mostra os mesmos dados


def test_servicos_termo_do_llm_sem_resultado_cai_no_plano_b(monkeypatch):
    usar(monkeypatch, chamada("listar_servicos", termo="xyzw"))
    r = agente.responder("Onde faço a matrícula na escola pública?")
    assert r["modo"] == "regras" and "nenhum serviço com o termo do LLM" in r["plano_b"]
    assert "Matrícula" in r["resposta"]  # o modo sem IA achou pelas palavras da pergunta


def test_servicos_termo_longo_do_llm_acha_por_palavra(monkeypatch):
    usar(monkeypatch, chamada("listar_servicos", termo="matrícula escola pública"),
         AIMessage(content="Encontrei este serviço no cadastro."))
    r = agente.responder("Onde faço a matrícula na escola pública?")
    assert r["modo"] == "llm" and "Matrícula" in r["resposta"]


# ---------------------------------------------------------------- polaridade das ferramentas (rodada 5)
def test_vagas_frase_com_polaridade_errada_vira_a_do_codigo(monkeypatch):
    monkeypatch.setitem(f.FONTES, "vagas", lambda: [False, True, False])
    usar(monkeypatch, chamada("consultar_vagas"), AIMessage(content="Sim, ainda há vagas disponíveis."))
    t = agente.responder("O estacionamento ficou cheio?")["resposta"]
    assert t.startswith("Não. Há vaga livre no estacionamento.") and "ainda há vagas" not in t


def test_vagas_frase_sem_polaridade_ganha_a_certa(monkeypatch):
    monkeypatch.setitem(f.FONTES, "vagas", lambda: [False, True, False])
    usar(monkeypatch, chamada("consultar_vagas"), AIMessage(content="A vaga PCD está livre agora."))
    assert agente.responder("A vaga de deficiente está livre?")["resposta"].startswith("Sim. A vaga PCD está livre agora.")


def test_transporte_pergunta_de_linha_nao_usa_frase_do_llm(monkeypatch):
    llm = usar(monkeypatch, chamada("resumo_frota"), AIMessage(content="Sim, o ônibus está na região Sul."))
    t = agente.responder("Que ônibus passa na rodoviária?")["resposta"]
    assert t.startswith("Não tenho linhas nem horários") and "região Sul." not in t
    assert len(llm.mensagens) == 1  # nem pediu a frase: a abertura do código é a resposta



def test_sim_nao_sai_da_frase_quando_a_pergunta_nao_e_de_sim_ou_nao(monkeypatch):
    usar(monkeypatch, chamada("buscar_consumidor", pergunta="Pix por engano"),
         AIMessage(content="Sim, devolva o valor pelo botão do app."))
    t = agente.responder("Caiu um Pix por engano na minha conta, o que eu faço?")["resposta"]
    assert t.startswith("Devolva o valor pelo botão do app.")


@pytest.mark.parametrize("com_llm", [True, False])
def test_dados_para_o_juiz_iguais_nos_dois_modos(monkeypatch, com_llm):
    import json
    if com_llm:
        usar(monkeypatch, chamada("situacao_voto", idade=17), AIMessage(content="Voto facultativo."))
    r = agente.responder("Tenho 17 anos, sou obrigado a votar?")
    assert r["modo"] == ("llm" if com_llm else "regras")
    dados = json.loads(r["dados_ferramenta"])
    assert "dos 18 aos 70 anos" in dados["regra_geral"] and dados["codigo"] == "facultativo"
