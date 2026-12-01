"""Testes do totem (Fase 3) com streamlit.testing.v1.AppTest e a API em memória."""
import pytest
from streamlit.testing.v1 import AppTest

from conftest import WEB

TELAS = ["Documentos", "Consumidor", "Vagas", "Energia", "Transporte", "Meu voto"]


def abrir(tela: str = "Documentos") -> AppTest:
    at = AppTest.from_file(str(WEB / "totem.py"), default_timeout=30)
    at.run()
    if tela != "Documentos":
        at.radio(key="tela").set_value(tela).run()
    return at


def texto(at: AppTest) -> str:
    return " ".join(m.value for m in at.markdown)


@pytest.mark.parametrize("tela", TELAS)
def test_toda_tela_abre_sem_erro(api, tela):
    at = abrir(tela)
    assert not at.exception
    assert "Protótipo educacional: não é canal oficial" in texto(at)  # aviso fixo no topo
    assert at.button(key="av_enviar_0")  # cartão de avaliação em toda tela


@pytest.mark.parametrize("tela", TELAS)
def test_api_fora_do_ar_mostra_mensagem_simples(api_fora_do_ar, tela):
    at = abrir(tela)
    assert not at.exception
    if tela == "Documentos":  # só chama a API ao perguntar: o erro aparece na conversa
        at.button(key="chip_0").click().run()
        assert "Não consegui falar com a Central" in at.session_state["msgs"][-1]["texto"]
    elif tela == "Meu voto":  # só chama a API depois de digitar a idade
        at.text_input(key="idade").set_value("17").run()
        assert any("Não consegui falar com a Central" in w.value for w in at.warning)
    else:
        assert any("Não consegui falar com a Central" in e.value for e in at.error)
    assert not at.exception


def test_documentos_pergunta_pronta_mostra_origem_e_aviso(api):
    at = abrir()
    at.button(key="chip_2").click().run()  # "Atendem aos sábados?"
    msgs = at.session_state["msgs"]
    assert len(msgs) == 3 and msgs[1]["texto"] == "Atendem aos sábados?"
    assert msgs[2]["origem"] == "fichas Aurora (fictício)" and "FC-07" in msgs[2]["fichas"]
    assert msgs[2]["aviso"].startswith("Aviso:")
    assert at.session_state["atend"]["tentativas"] == 1


def test_documentos_cpf_fica_mascarado_na_sessao(api):
    at = abrir()
    at.button(key="chip_4").click().run()  # "Meu CPF é 123.456.789-09"
    guardado = at.session_state["msgs"][1]["texto"]
    assert "123" not in guardado and "•" in guardado
    assert "123.456" not in texto(at)


def test_avaliacao_registra_atendimento_anonimo_e_zera_a_sessao(api):
    at = abrir()
    at.button(key="chip_0").click().run()
    at.session_state["av_resolveu_0"] = "Sim"
    at.session_state["av_nota_0"] = "4"
    at.run()
    at.button(key="av_enviar_0").click().run()
    assert not at.exception
    linhas = api.get("/atendimentos/exportar.csv").text.strip().splitlines()
    assert len(linhas) == 2
    data, tema, confianca, tentativas, tempo, nota, resolveu = linhas[1].split(",")
    assert (tema, tentativas, nota, resolveu) == ("Documentos", "1", "4", "1")
    assert len(at.session_state["msgs"]) == 1 and at.session_state["atend"]["tentativas"] == 0
    assert any("registrada de forma anônima" in s.value for s in at.success)


def test_consumidor_busca_e_guarda_confianca(api):
    at = abrir("Consumidor")
    at.text_input(key="campo_busca").set_value("caí num golpe do Pix")
    at.button[0].click()  # o envio do formulário é o 1º botão da tela
    at.run()
    r = at.session_state["resultado_consumidor"]
    assert r["encontrou"] and at.session_state["atend"]["confianca"] == r["pontos"]


def test_vagas_mostra_os_sensores(api):
    api.post("/vagas", json={"ocupadas": [False, True, False]})
    at = abrir("Vagas")
    t = texto(at)
    assert "2 de 3 vagas livres" in t and "Vagas livres: 2" in t and "Ocupada" in t


def test_energia_botoes_mudam_e_recalculam(api):
    at = abrir("Energia")
    at.button(key="mais_pessoas").click().run()
    assert at.session_state["pessoas"] == 5
    assert "kWh por mês" in texto(at) and "R$" in texto(at)


def test_voto_17_anos_e_entrada_estranha_nao_vai_para_a_api(api, monkeypatch):
    import cliente
    chamadas = []
    original = cliente.voto
    monkeypatch.setattr(cliente, "voto", lambda *a: chamadas.append(a) or original(*a))
    at = abrir("Meu voto")
    at.text_input(key="idade").set_value("17").run()
    assert "Voto facultativo" in texto(at) and len(chamadas) == 1
    at.text_input(key="idade").set_value("1a7").run()
    assert any("Use só números" in w.value for w in at.warning) and len(chamadas) == 1


def test_transporte_mostra_as_quatro_regioes(api):
    t = texto(abrir("Transporte"))
    assert all(r in t for r in ("Norte", "Sul", "Leste", "Oeste")) and "72 ônibus" in t
