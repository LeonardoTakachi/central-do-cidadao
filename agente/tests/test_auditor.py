"""
Testes do auditor (Fase 2) só com perguntas que NÃO estão no golden. O auditor é genérico:
lê a linha da ficha usada, completa fatos que faltam e remove passos sem apoio na ficha.
"""
import csv
import os
import sys
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage

os.environ.pop("GROQ_API_KEY", None)
PASTA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PASTA))

import agente  # noqa: E402
from auditor import auditar, fatos  # noqa: E402

GOLDEN = {l["mensagem"] for l in csv.DictReader(open(PASTA / "golden.csv", encoding="utf-8"))}


class LLMFixo:
    def __init__(self, texto):
        self.texto = texto

    def invoke(self, msgs):
        return AIMessage(content=self.texto)


def responder_com(monkeypatch, pergunta, resposta_llm):
    assert pergunta not in GOLDEN  # o auditor não pode depender do golden
    monkeypatch.setattr(agente, "LLM", LLMFixo(resposta_llm))
    return agente.responder(pergunta)


def test_fatos_genericos():
    assert fatos("Pelo portal, em PDF: R$ 49,00, pronta em 3 dias úteis.") == ["r$ 49,00", "3 dias uteis"]
    assert fatos("Horário: segunda a sexta, das 8h às 17h.") == ["8h", "17h"]
    assert "em caso de roubo ou furto" in fatos("Em caso de roubo ou furto: boletim de ocorrência.")


def test_completa_prazo_da_mesma_linha(monkeypatch):
    r = responder_com(monkeypatch, "Quanto custa a certidão de casamento no balcão?", "R$ 55,00.")
    assert r["modo"] == "llm" and "5 dias úteis" in r["resposta"] and "Da ficha FC-05" in r["resposta"]
    assert r["auditoria"]["completou"][0]["faltava"] == ["5 dias uteis"]


def test_completa_condicao(monkeypatch):
    r = responder_com(monkeypatch, "Quando posso renovar minha carteira de motorista?",
                      "Você pode renovar antes do vencimento.")
    assert "a partir de 30 dias antes do vencimento" in r["resposta"]


def test_completa_horario(monkeypatch):
    r = responder_com(monkeypatch, "Que horas a Central abre?", "A Central abre às 8h.")
    assert "17h" in r["resposta"]


def test_remove_passos_inventados_e_renumera(monkeypatch):
    llm = ("Para pagar a guia:\n\n1. Abra o aplicativo do banco.\n2. Escaneie o QR code da guia.\n"
           "3. Gere e pague a guia de R$ 38,00 pelo portal.")
    r = responder_com(monkeypatch, "Como pago a guia da identidade?", llm)
    assert "aplicativo do banco" not in r["resposta"] and "QR code" not in r["resposta"]
    assert "1. Gere e pague a guia de R$ 38,00" in r["resposta"]
    assert len(r["auditoria"]["removeu"]) == 2


def test_resposta_completa_fica_igual(monkeypatch):
    texto = "A segunda via custa R$ 38,00, paga por guia gerada no portal."
    r = responder_com(monkeypatch, "Qual o valor da segunda via da identidade?", texto)
    assert r["auditoria"] == {"completou": [], "removeu": []}
    assert r["resposta"].startswith(texto)


def test_nao_roda_no_offline_nem_nas_ferramentas():
    assert agente.responder("Qual o valor da segunda via da identidade?")["auditoria"] == {}
    assert agente.responder("banho de 10 minutos, somos 3")["auditoria"] == {}


@pytest.mark.parametrize("texto", ["", "Não encontrei essa informação."])
def test_sem_fichas_nao_mexe(texto):
    assert auditar(texto, []) == (texto, {"completou": [], "removeu": []})
