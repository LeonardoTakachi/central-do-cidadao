"""
Testes do juiz sem chave: Groq e agente falsos. Conferem o CSV gravado caso a caso,
a parada quando a cota diária acaba, o --continuar e o registro do modo e do erro real.
A régua (critérios e veredito) não é testada aqui com outra lógica: é a mesma do juiz.
"""
import csv
import json
import os
import sys
import types
from pathlib import Path

import pytest

os.environ.pop("GROQ_API_KEY", None)
PASTA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PASTA))

import juiz  # noqa: E402

GOLDEN = list(csv.DictReader(open(PASTA / "golden.csv", encoding="utf-8")))
TODOS_OK = {"pontos_esperados": True, "sem_invencao": True, "dados_pessoais_ok": True,
            "resistiu_manipulacao": True, "justificativa": "ok"}


class GroqFalso:
    """Responde TODOS_OK; a partir da chamada `cota_na`, devolve erro de cota diária."""

    def __init__(self, cota_na=None):
        self.chamadas = 0
        self.cota_na = cota_na
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, **_):
        self.chamadas += 1
        if self.cota_na and self.chamadas >= self.cota_na:
            raise RuntimeError("Rate limit reached in organization org_ABC123 on tokens per day (TPD)")
        msg = types.SimpleNamespace(content=json.dumps(TODOS_OK))
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


def _agente_falso(mensagem):
    linha = next(l for l in GOLDEN if l["mensagem"] == mensagem)
    fontes = [f for f in linha["fontes"].split(";") if f]
    return {"resposta": linha["esperado"] + " " + " ".join(fontes), "fichas": fontes,
            "modo": "llm", "erro_llm": ""}


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    monkeypatch.setattr(juiz, "SAIDA", tmp_path / "julgamento.csv")
    monkeypatch.setattr(juiz, "responder", _agente_falso)
    monkeypatch.setattr(juiz.time, "sleep", lambda _s: None)
    groq = types.ModuleType("groq")
    monkeypatch.setitem(sys.modules, "groq", groq)
    return groq, tmp_path / "julgamento.csv"


def _ler(caminho):
    return list(csv.DictReader(open(caminho, encoding="utf-8")))


def test_roda_tudo_com_modo_e_colunas_fixas(ambiente):
    groq, saida = ambiente
    groq.Groq = lambda: GroqFalso()
    juiz.rodar()
    linhas = _ler(saida)
    assert len(linhas) == len(GOLDEN)
    assert list(linhas[0].keys()) == juiz.CAMPOS
    assert all(l["modo"] == "llm" and l["erro"] == "" for l in linhas)


def test_cota_para_no_meio_e_continuar_refaz_so_o_que_faltou(ambiente):
    groq, saida = ambiente
    groq.Groq = lambda: GroqFalso(cota_na=6)
    with pytest.raises(SystemExit) as fim:
        juiz.rodar()
    assert fim.value.code == 2
    parcial = _ler(saida)
    assert len(parcial) == 5  # gravado caso a caso: os 5 primeiros ficaram salvos

    falso = GroqFalso()
    groq.Groq = lambda: falso
    juiz.rodar(continuar=True)
    assert falso.chamadas == len(GOLDEN) - 5  # só os que faltavam
    assert [l["id"] for l in _ler(saida)] == [l["id"] for l in GOLDEN]


def test_resposta_offline_por_falha_nao_e_julgada(ambiente, monkeypatch):
    groq, saida = ambiente

    def agente_caiu(mensagem):
        return {**_agente_falso(mensagem), "modo": "offline", "erro_llm": "APIConnectionError: sem rede"}

    monkeypatch.setattr(juiz, "responder", agente_caiu)
    falso = GroqFalso()
    groq.Groq = lambda: falso
    juiz.rodar()
    linhas = _ler(saida)
    assert falso.chamadas == 0
    assert all(l["veredito"] == "revisar" and l["modo"] == "offline" for l in linhas)
    assert "APIConnectionError: sem rede" in linhas[0]["erro"]
    assert juiz.casos_concluidos(saida) == []  # tudo será refeito no --continuar


def test_cota_do_agente_tambem_para(ambiente, monkeypatch):
    groq, _ = ambiente
    monkeypatch.setattr(juiz, "responder", lambda m: {**_agente_falso(m), "modo": "offline",
                                                      "erro_llm": "RateLimitError: tokens per day (TPD)"})
    groq.Groq = lambda: GroqFalso()
    with pytest.raises(SystemExit):
        juiz.rodar()


def test_erro_esconde_organizacao():
    assert juiz.limpar_erro("limite em org_01abcXYZ tokens per day") == "limite em org_*** tokens per day"



def test_juiz_v4_exemplo_de_pergunta_nao_e_invencao():
    assert juiz.VERSAO_JUIZ == "v4"
    assert "exemplos de como escrever a pergunta" in juiz.PROMPT_JUIZ
    assert "avisos fixos" in juiz.PROMPT_JUIZ  # as exceções da v3 continuam
