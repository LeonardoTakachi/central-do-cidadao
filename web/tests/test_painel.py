"""Testes do painel do gestor (Fase 3) com AppTest e a API em memória."""
from streamlit.testing.v1 import AppTest

from conftest import WEB


def abrir() -> AppTest:
    at = AppTest.from_file(str(WEB / "painel.py"), default_timeout=30)
    at.run()
    return at


def texto(at: AppTest) -> str:
    return " ".join(m.value for m in at.markdown)


def test_painel_abre_com_as_quatro_abas(api):
    at = abrir()
    assert not at.exception and len(at.tabs) == 4
    t = texto(at)
    assert "Protótipo educacional: dados fictícios e simulados" in t  # aviso na primeira linha
    assert "Serviços cadastrados" in t and "Facilidade de uso" in t and "Aguardando os sensores" in t
    assert any("Base simulada" in i.value for i in at.info)


def test_painel_api_fora_do_ar_nao_quebra(api_fora_do_ar):
    at = abrir()
    assert not at.exception
    assert any("Não consegui falar com a Central" in e.value for e in at.error)


def test_cadastrar_editar_e_excluir_servico(api):
    at = abrir()
    form_novo = at.text_input  # ordem dos campos: novo serviço primeiro, depois edição
    at.number_input[0].set_value(990)
    form_novo[0].set_value("Castração de pets")
    at.text_area[0].set_value("Mutirão gratuito de castração")
    form_novo[1].set_value("Tutores de cães e gatos")
    form_novo[2].set_value("Centro de Controle de Zoonoses")
    next(b for b in at.button if b.label == "Cadastrar").click().run()
    assert not at.exception and any("990 cadastrado" in s.value for s in at.success)
    assert api.get("/servicos/990").json()["titulo"] == "Castração de pets"
    assert 990 in list(at.dataframe[0].value["ID"])  # a tabela já mostra o serviço novo
    assert at.selectbox(key="servico_editar").value == "990 · Castração de pets"  # e a edição abre nele

    assert at.text_input[0].value == ""  # o formulário de cadastro voltou vazio
    at.text_input(key="ed_titulo_990").set_value("Castração gratuita de pets")
    next(b for b in at.button if b.label == "Salvar alterações").click().run()
    assert api.get("/servicos/990").json()["titulo"] == "Castração gratuita de pets"

    assert any("Alterações salvas" in s.value for s in at.success)
    excluir = next(b for b in at.button if b.label == "Excluir serviço")
    assert excluir.disabled  # só depois de confirmar
    at.checkbox(key="confirma_exclusao").check().run()
    next(b for b in at.button if b.label == "Excluir serviço").click().run()
    assert api.get("/servicos/990").status_code == 404
    assert any("990 excluído" in s.value for s in at.success) and not at.exception


def test_modo_demonstracao_envia_leitura_dos_sensores(api):
    at = abrir()
    at.checkbox(key="sim_vaga_2").check().run()
    next(b for b in at.button if b.label == "Enviar leitura").click().run()
    r = api.get("/vagas").json()
    assert r["livres"] == 2 and r["pcd_livre"] is False


def test_aba_atendimentos_mostra_registros_anonimos(api):
    api.post("/atendimentos", json={"tema": "Energia", "tempo_s": 20, "tentativas": 1, "resolveu": True, "nota": 5})
    at = abrir()
    assert not at.exception
    tabela = at.dataframe[-1].value
    assert list(tabela.columns) == ["Data", "Tema", "Confiança", "Tentativas", "Tempo (s)", "Nota", "Resolveu"]
    assert tabela.iloc[0]["Tema"] == "Energia"
