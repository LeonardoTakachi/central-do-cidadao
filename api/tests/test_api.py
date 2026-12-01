"""
Testes da API (sem subir servidor: usa o TestClient do FastAPI).
Rodar na pasta api/:  python -m pytest tests -q
"""
import os
import sys
from pathlib import Path

import pytest

os.environ["GROQ_API_KEY"] = ""  # vazio: o .env da raiz não sobrescreve, e o agente fica offline   # agente em modo offline
os.environ["VAGAS_TOKEN"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from rotas import atendimentos as rota_atendimentos  # noqa: E402
from rotas import servicos as rota_servicos  # noqa: E402
from rotas import vagas as rota_vagas  # noqa: E402

c = TestClient(app)


@pytest.fixture(autouse=True)
def estado_limpo(tmp_path, monkeypatch):
    # o catálogo JSON vai para uma pasta temporária: os testes não mexem em dados/
    monkeypatch.setattr(rota_servicos, "ARQUIVO_CATALOGO", tmp_path / "catalogo_servicos.json")
    monkeypatch.setattr(rota_atendimentos, "ARQUIVO_BANCO", tmp_path / "central.sqlite3")
    rota_servicos.carregar_exemplos()
    rota_vagas._estado.update(ocupadas=None, atualizado_em=None)


def test_inicio_lista_rotas():
    r = c.get("/").json()
    assert r["status"] == "ok"
    for rota in ("/perguntar", "/buscar", "/servicos", "/regras/voto", "/energia/simular",
                 "/frota", "/vagas", "/indicadores", "/atendimentos"):
        assert rota in r["rotas"]


# ---------------------------------------------------------------- /perguntar
def test_perguntar_cita_ficha_e_avisa():
    r = c.post("/perguntar", json={"mensagem": "Quanto custa a segunda via do RG?"}).json()
    assert "FC-01" in r["fichas"] and "38,00" in r["resposta"] and "não é um canal oficial" in r["resposta"]


def test_perguntar_oculta_cpf_e_nao_repete():
    r = c.post("/perguntar", json={"mensagem": "Meu CPF é 123.456.789-09. Pode ver minha situação?"}).json()
    assert "CPF" in r["dados_removidos"] and "123.456" not in r["resposta"]
    assert r["resposta"].count("não informe") + r["resposta"].count("Não envie") == 1


def test_perguntar_vazia_nao_e_erro():
    r = c.post("/perguntar", json={"mensagem": ""})
    assert r.status_code == 200 and "Não recebi" in r.json()["resposta"]


# ---------------------------------------------------------------- /buscar
def test_buscar_encontra_com_confianca():
    r = c.post("/buscar", json={"pergunta": "Quero desistir de uma compra pela internet"}).json()
    assert r["encontrou"] and r["confianca"] == "ALTA" and r["orientacao"]["id"] == 1
    assert len(r["alternativas"]) <= 2


def test_buscar_recusa_dado_pessoal():
    r = c.post("/buscar", json={"pergunta": "meu email é ana@exemplo.com"}).json()
    assert r["recusado"] and not r["encontrou"] and "ana@" not in str(r)


def test_buscar_nao_encontrou_mostra_categorias():
    r = c.post("/buscar", json={"pergunta": "previsão do tempo amanhã"}).json()
    assert not r["encontrou"] and r["categorias"]


def test_buscar_categorias():
    cats = c.get("/buscar/categorias").json()["categorias"]
    assert c.get(f"/buscar/categorias/{cats[0]}").status_code == 200
    assert c.get("/buscar/categorias/Inexistente").status_code == 404


# ---------------------------------------------------------------- /servicos
def test_servicos_crud_completo():
    novo = {"id": 999, "titulo": "Cartão SUS", "categoria": "Saúde", "descricao": "Emissão do cartão",
            "publico_alvo": "Todos", "canal": "UBS"}
    assert c.post("/servicos", json=novo).status_code == 201
    assert c.post("/servicos", json=novo).status_code == 409          # ID duplicado
    assert c.get("/servicos/999").json()["titulo"] == "Cartão SUS"
    assert c.put("/servicos/999", json={"canal": "UBS ou app"}).json()["canal"] == "UBS ou app"
    assert c.delete("/servicos/999").status_code == 200
    assert c.get("/servicos/999").status_code == 404


def test_servicos_exportar_igual_ao_cadastro_e_nao_vira_id():
    r = c.get("/servicos/exportar")
    assert r.status_code == 200  # a rota vem antes de /{id_servico}
    exportado = r.json()
    assert exportado["total"] == 8 == len(exportado["servicos"])
    # ordem do cadastro (lista encadeada), não a ordem por ID que o GET /servicos aplica
    assert [s["id"] for s in exportado["servicos"]] == [s.id for s in rota_servicos.LISTA]


def test_servicos_toda_alteracao_grava_o_json():
    import json
    arquivo = rota_servicos.ARQUIVO_CATALOGO

    def no_arquivo():
        return {s["id"]: s for s in json.loads(arquivo.read_text(encoding="utf-8"))["servicos"]}

    assert not arquivo.exists()  # só carregar os exemplos não grava
    novo = {"id": 997, "titulo": "Vacinação", "categoria": "Saúde", "descricao": "Campanha",
            "publico_alvo": "Todos", "canal": "UBS"}
    c.post("/servicos", json=novo)
    assert no_arquivo()[997]["titulo"] == "Vacinação"
    c.put("/servicos/997", json={"canal": "UBS e escolas"})
    assert no_arquivo()[997]["canal"] == "UBS e escolas"
    c.delete("/servicos/997")
    assert 997 not in no_arquivo()
    assert json.loads(arquivo.read_text(encoding="utf-8")) == c.get("/servicos/exportar").json()
    assert not arquivo.with_suffix(".tmp").exists()  # gravação atômica não deixa sobra


def test_servicos_falha_nao_grava():
    c.post("/servicos", json={"id": 101, "titulo": "x", "categoria": "Saúde", "descricao": "x",
                              "publico_alvo": "x", "canal": "x"})  # ID 101 já existe: 409
    c.delete("/servicos/123456")                                    # não existe: 404
    assert not rota_servicos.ARQUIVO_CATALOGO.exists()


def test_servicos_validacao():
    ruim = {"id": 0, "titulo": " ", "categoria": "Esportes", "descricao": "x", "publico_alvo": "x", "canal": "x"}
    r = c.post("/servicos", json=ruim)
    assert r.status_code == 422
    campos = {p["campo"] for p in r.json()["problemas"]}
    assert {"id", "titulo", "categoria"} <= campos
    assert c.put("/servicos/101", json={}).status_code == 422


def test_servicos_ordena_e_pesquisa():
    titulos = [s["titulo"] for s in c.get("/servicos", params={"ordenar_por": "titulo"}).json()["servicos"]]
    assert titulos == sorted(titulos, key=str.casefold)
    r = c.get("/servicos", params={"campo": "categoria", "termo": "saude"}).json()
    assert r["total"] >= 1 and all(s["categoria"] == "Saúde" for s in r["servicos"])
    ids = [s["id"] for s in c.get("/servicos").json()["servicos"]]
    assert ids == sorted(ids)
    assert c.get("/servicos", params={"ordenar_por": "cor"}).status_code == 422


def test_servicos_oculta_dado_pessoal():
    novo = {"id": 998, "titulo": "Teste", "categoria": "Outros", "descricao": "Fale com 123.456.789-09",
            "publico_alvo": "Todos", "canal": "Balcão"}
    r = c.post("/servicos", json=novo).json()
    assert "123.456" not in r["descricao"] and r["dados_removidos"] == ["CPF"]


# ---------------------------------------------------------------- /regras
@pytest.mark.parametrize("idade, alf, codigo", [("15", True, "nao_pode"), ("17", True, "facultativo"),
                                                ("30", True, "obrigatorio"), ("30", False, "facultativo"),
                                                ("75", True, "facultativo")])
def test_voto(idade, alf, codigo):
    assert c.get("/regras/voto", params={"idade": idade, "alfabetizado": alf}).json()["codigo"] == codigo


def test_voto_invalido_e_tabela():
    assert c.get("/regras/voto", params={"idade": "-3"}).status_code == 422
    linhas = c.get("/regras/voto/tabela-verdade").json()["linhas"]
    assert len(linhas) == 16 and sum(l["P"] is None for l in linhas) == 8


# ---------------------------------------------------------------- /energia
def test_energia_simular_bate_com_trabalho():
    r = c.post("/energia/simular", json={"minutos": 12, "pessoas": 4}).json()
    assert r["reais_mes_atual"] == 135 and r["a_economia_reais_mes"] == 88


def test_energia_limites():
    assert c.post("/energia/simular", json={"minutos": 0, "pessoas": 4}).status_code == 422
    assert c.post("/energia/simular", json={"minutos": 10, "pessoas": 99}).status_code == 422


def test_energia_conversa_com_estado():
    r1 = c.post("/energia/conversar", json={"mensagem": "banho de 12 minutos, somos 4"}).json()
    assert "135" in r1["resposta"] and r1["estado"]["pessoas"] == 4
    r2 = c.post("/energia/conversar", json={"mensagem": "meu cpf é 123.456.789-09", "estado": r1["estado"]}).json()
    assert "123.456" not in r2["resposta"] and r2["dados_removidos"] == ["CPF"]


# ---------------------------------------------------------------- /frota
def test_frota():
    r = c.get("/frota").json()
    assert r["atual"] == [12, 20, 16, 24] and r["proposta"] == [14, 19, 18, 21] and r["total"] == 72
    d = c.get("/frota/diagnostico").json()
    assert d["tipo"] == "SPD" and d["preserva_total"] and d["nao_negativa"]


# ---------------------------------------------------------------- /vagas
def test_vagas_fluxo():
    assert c.get("/vagas").json()["sem_dados"]
    r = c.post("/vagas", json={"ocupadas": [False, True, False]}).json()
    assert r["livres"] == 2 and r["pcd_livre"] and r["cancela"] == "aberta"
    r = c.post("/vagas", json={"ocupadas": [True, True, True]}).json()
    assert r["lotado"] and r["display"][0] == "LOTADO!"
    assert c.get("/vagas").json()["lotado"]
    assert c.post("/vagas", json={"ocupadas": [True, False]}).status_code == 422


def test_vagas_token(monkeypatch):
    monkeypatch.setenv("VAGAS_TOKEN", "segredo")
    corpo = {"ocupadas": [False, False, False]}
    assert c.post("/vagas", json=corpo).status_code == 401
    assert c.post("/vagas", json=corpo, headers={"X-Token": "segredo"}).status_code == 200


# ---------------------------------------------------------------- /indicadores
def test_indicadores():
    r = c.get("/indicadores").json()
    assert r["base"] == "simulada" and r["atendimentos"] > 0 and 0 <= r["taxa_resolucao"] <= 1
    m = c.get("/indicadores/modelos").json()
    assert 0 <= m["logistica"]["acuracia"] <= 1 and "tempo_s" in m["multipla"]["coef"]


# ---------------------------------------------------------------- privacidade nos erros
def test_erro_de_validacao_nao_ecoa_entrada():
    r = c.post("/energia/simular", json={"minutos": "123.456.789-09", "pessoas": 2})
    assert r.status_code == 422 and "123.456" not in r.text


# ---------------------------------------------------------------- agente lê o estado ao vivo da API
def test_perguntar_vagas_le_o_ultimo_envio_dos_sensores():
    assert "Ainda não recebemos" in c.post("/perguntar", json={"mensagem": "tem vaga PCD?"}).json()["resposta"]
    c.post("/vagas", json={"ocupadas": [False, True, True]})
    r = c.post("/perguntar", json={"mensagem": "tem vaga PCD?"}).json()
    assert r["modo"] == "regras" and "A vaga PCD está ocupada" in r["resposta"] and "Vagas livres: 1 de 3." in r["resposta"]


def test_perguntar_servicos_le_o_cadastro_da_api():
    novo = {"id": 996, "titulo": "Castração de pets", "categoria": "Saúde", "descricao": "Mutirão gratuito",
            "publico_alvo": "Tutores", "canal": "Centro de Zoonoses"}
    c.post("/servicos", json=novo)
    r = c.post("/perguntar", json={"mensagem": "Tem serviço de castração?"}).json()
    assert "Castração de pets" in r["resposta"]


def test_perguntar_repassa_origem():
    assert c.post("/perguntar", json={"mensagem": "Quanto custa a segunda via do RG?"}).json()["origem"] == "fichas Aurora (fictício)"
    assert c.post("/perguntar", json={"mensagem": "tem vaga PCD?"}).json()["origem"] == "sensores"


def test_perguntar_nao_repassa_erro_do_llm(monkeypatch):
    import agente

    class LLMQueFalha:
        def bind_tools(self, tools, **kw):
            return self

        def invoke(self, msgs):
            raise RuntimeError("RateLimitError: tokens per day (TPD)")

    monkeypatch.setattr(agente, "LLM", LLMQueFalha())
    corpo = c.post("/perguntar", json={"mensagem": "Quanto custa a segunda via do RG?"}).json()
    assert corpo["modo"] == "offline" and "38,00" in corpo["resposta"]
    assert "erro_llm" not in corpo and "plano_b" not in corpo and "RateLimit" not in str(corpo)


# ---------------------------------------------------------------- Fase 2: origem e "Feito quando"
@pytest.mark.parametrize("mensagem,origem", [
    ("Quanto custa a segunda via do RG?", "fichas Aurora (fictício)"),
    ("Caí num golpe do Pix", "gov.br/Procon (real)"),
    ("banho de 10 minutos, somos 3", "simulação (premissas Enel SP)"),
    ("tem vaga PCD?", "sensores"),
    ("Meu voto é obrigatório com 17 anos?", "Constituição Federal (real) + fichas Aurora (fictício)"),
    ("Tem serviço de vacinação?", "cadastro de serviços da Central (fictício)"),
    ("Quantos ônibus a região Norte tem?", "simulação (dados hipotéticos do enunciado)"),
    ("Quanto custa o passaporte?", "regras do assistente"),
])
def test_perguntar_repassa_origem_de_todos_os_dominios(mensagem, origem):
    assert c.post("/perguntar", json={"mensagem": mensagem}).json()["origem"] == origem


class LLMQueChamaAFerramenta:
    """LLM falso: chama a ferramenta que recebeu (com os argumentos dados) e escreve uma frase."""

    def __init__(self, args):
        self.args, self.recebidas, self.passo = args, [], 0

    def bind_tools(self, tools, **kw):
        self.recebidas.append([t.__name__ for t in tools])
        return self

    def invoke(self, msgs):
        from langchain_core.messages import AIMessage
        self.passo += 1
        if self.passo == 1:
            return AIMessage(content="", tool_calls=[{"name": self.recebidas[0][0], "args": self.args, "id": "1"}])
        return AIMessage(content="Veja o resultado da consulta.")


FEITO_QUANDO = [  # (mensagem, ferramenta certa, argumentos do LLM, trecho do bloco, origem)
    ("tem vaga PCD?", "consultar_vagas", {}, "Vaga PCD: livre.", "sensores"),
    ("meu voto é obrigatório com 17 anos?", "situacao_voto", {"idade": 17}, "voto facultativo", "Constituição Federal (real)"),
    ("banho de 10 minutos, somos 3", "simular_energia", {"minutos": 10, "pessoas": 3}, "kWh", "simulação (premissas Enel SP)"),
    ("caí num golpe do Pix", "buscar_consumidor", {"pergunta": "golpe do Pix"}, "Fonte:", "gov.br/Procon (real)"),
]


@pytest.mark.parametrize("com_llm", [False, True], ids=["sem IA", "com IA"])
@pytest.mark.parametrize("mensagem,ferramenta,args,trecho,origem", FEITO_QUANDO, ids=[f[1] for f in FEITO_QUANDO])
def test_feito_quando_fase2(monkeypatch, com_llm, mensagem, ferramenta, args, trecho, origem):
    import agente
    c.post("/vagas", json={"ocupadas": [False, True, False]})  # vaga 3 (PCD) livre
    llm = LLMQueChamaAFerramenta(args) if com_llm else None
    monkeypatch.setattr(agente, "LLM", llm)
    corpo = c.post("/perguntar", json={"mensagem": mensagem}).json()
    assert corpo["modo"] == ("llm" if com_llm else "regras")
    assert corpo["origem"].startswith(origem) and trecho in corpo["resposta"]
    if com_llm:
        assert llm.recebidas[0] == [ferramenta]  # o roteador entregou só a ferramenta certa
        assert corpo["resposta"].split("\n\n")[0].endswith("Veja o resultado da consulta.")



# ---------------------------------------------------------------- Fase 3: /atendimentos
ATENDIMENTO = {"tema": "Documentos", "tempo_s": 42.5, "tentativas": 2, "resolveu": True,
               "confianca": 7, "nota": 5}


def test_atendimentos_registra_e_exporta_sem_texto():
    r = c.post("/atendimentos", json=ATENDIMENTO)
    assert r.status_code == 201 and r.json() == {"registrado": True, "total": 1}
    c.post("/atendimentos", json={**ATENDIMENTO, "tema": "Energia", "confianca": None, "nota": 3})
    csv_texto = c.get("/atendimentos/exportar.csv").text
    linhas = csv_texto.strip().splitlines()
    assert linhas[0] == "data,tema,confianca_pontos,tentativas,tempo_s,nota,resolveu" and len(linhas) == 3
    data = linhas[1].split(",")[0]
    assert len(data) == 10 and data[4] == "-" and data[7] == "-"  # só AAAA-MM-DD, sem hora


@pytest.mark.parametrize("mudanca", [
    {"tema": "Política"}, {"tempo_s": -1}, {"tempo_s": 99999}, {"tentativas": 0},
    {"nota": 0}, {"nota": 6}, {"confianca": 99}, {"resolveu": "talvez"},
])
def test_atendimentos_validacao(mudanca):
    assert c.post("/atendimentos", json={**ATENDIMENTO, **mudanca}).status_code == 422


@pytest.mark.parametrize("extra", [{"mensagem": "Meu CPF é 123.456.789-09"}, {"ip": "10.0.0.1"},
                                   {"nome": "Fulano"}])
def test_atendimentos_recusa_texto_livre_e_nao_ecoa(extra):
    r = c.post("/atendimentos", json={**ATENDIMENTO, **extra})
    assert r.status_code == 422 and "123.456" not in r.text and "Fulano" not in r.text
    assert c.get("/atendimentos/exportar.csv").text.strip().count("\n") == 0  # nada gravado


def test_indicadores_base_real_a_partir_de_30():
    for i in range(29):
        c.post("/atendimentos", json={**ATENDIMENTO, "tempo_s": 30 + i, "tentativas": 1 + i % 3,
                                      "nota": 1 + i % 5, "resolveu": i % 4 != 0, "confianca": i % 12})
    r = c.get("/indicadores").json()
    assert r["base"] == "simulada" and r["atendimentos_reais"] == 29 and "29" in r["aviso"]
    c.post("/atendimentos", json=ATENDIMENTO)
    r = c.get("/indicadores").json()
    assert r["base"] == "real" and r["atendimentos"] == 30 and r["por_tema"] == {"Documentos": 30}
    m = c.get("/indicadores/modelos").json()
    assert m["base"] == "real" and "r2" in m["bivariada"]



# ---------------------------------------------------------------- Fase 3: catálogo ao iniciar
def test_carregar_catalogo_do_json(tmp_path):
    arquivo = tmp_path / "catalogo.json"
    c.post("/servicos", json={"id": 990, "titulo": "Castração de pets", "categoria": "Saúde",
                              "descricao": "Mutirão gratuito", "publico_alvo": "Tutores", "canal": "CCZ"})
    arquivo.write_text(c.get("/servicos/exportar").text, encoding="utf-8")
    rota_servicos.carregar_exemplos()
    assert c.get("/servicos/990").status_code == 404
    assert rota_servicos.carregar_catalogo(arquivo)
    assert c.get("/servicos/990").json()["titulo"] == "Castração de pets"


@pytest.mark.parametrize("conteudo", [None, "isto não é json", '{"servicos": [{"id": 1}]}'])
def test_catalogo_ausente_ou_invalido_nao_muda_nada(tmp_path, conteudo):
    arquivo = tmp_path / "catalogo.json"
    if conteudo is not None:
        arquivo.write_text(conteudo, encoding="utf-8")
    antes = c.get("/servicos/exportar").json()
    assert rota_servicos.carregar_catalogo(arquivo) is False
    assert c.get("/servicos/exportar").json() == antes


def test_indicadores_agente_le_o_placar_do_juiz(tmp_path, monkeypatch):
    from rotas import indicadores as rota_indicadores
    (tmp_path / "resultados").mkdir()
    (tmp_path / "golden.csv").write_text("id\n1\n2\n27\n", encoding="utf-8")
    arquivo = tmp_path / "resultados" / "julgamento.csv"
    monkeypatch.setattr(rota_indicadores, "ARQUIVO_JUIZ", arquivo)
    assert c.get("/indicadores/agente").json()["disponivel"] is False
    arquivo.write_text("id,veredito\n1,correto\n2,incorreto\n27,correto\n", encoding="utf-8")
    r = c.get("/indicadores/agente").json()
    assert (r["corretos"], r["total"]) == (2, 3) and r["originais"] == {"corretos": 1, "total": 2}
    assert r["novas"] == {"corretos": 1, "total": 1}
    arquivo.write_text("id,veredito\n1,correto\n", encoding="utf-8")  # rodada pela metade
    assert c.get("/indicadores/agente").json()["disponivel"] is False



# ---------------------------------------------------------------- .env carregado ao iniciar
def test_testes_rodam_offline_mesmo_com_env_na_raiz():
    assert c.get("/").json()["agente"].startswith("modo offline")


def test_carregar_env_le_o_arquivo_sem_sobrescrever(tmp_path, monkeypatch):
    import main
    arquivo = tmp_path / ".env"
    arquivo.write_text("CENTRAL_TESTE_A=do_arquivo\nCENTRAL_TESTE_B=do_arquivo\n", encoding="utf-8")
    monkeypatch.delenv("CENTRAL_TESTE_A", raising=False)
    monkeypatch.setenv("CENTRAL_TESTE_B", "do_terminal")
    assert main.carregar_env(arquivo) is True
    assert os.environ["CENTRAL_TESTE_A"] == "do_arquivo" and os.environ["CENTRAL_TESTE_B"] == "do_terminal"
    monkeypatch.delenv("CENTRAL_TESTE_A")


def test_sem_env_segue_como_hoje(tmp_path):
    import main
    assert main.carregar_env(tmp_path / "nao_existe.env") is False
