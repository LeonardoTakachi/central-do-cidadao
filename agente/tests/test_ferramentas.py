"""Testes das 6 ferramentas (Fase 2), com entradas válidas e inválidas. Sem LLM e sem API."""
import os
import sys
from pathlib import Path

import pytest

os.environ.pop("GROQ_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ferramentas as f  # noqa: E402
from calculadora_energia import estimar_para_usuario  # noqa: E402


def test_todas_tem_ok_e_origem():
    for nome, fn in f.FERRAMENTAS.items():
        args = {"situacao_voto": (17,), "simular_energia": (10, 3), "buscar_consumidor": ("golpe do pix",)}
        r = fn(*args.get(nome, ()))
        assert r["ok"] is True and r["origem"], nome


# ---------------------------------------------------------------- vagas
def test_vagas_sem_api_diz_sem_dados():
    assert f.consultar_vagas() == {"ok": True, "sem_dados": True, "origem": "sensores"}


def test_vagas_com_fonte_registrada(monkeypatch):
    monkeypatch.setitem(f.FONTES, "vagas", lambda: [True, False, True])
    r = f.consultar_vagas()
    assert r["livres"] == 1 and not r["pcd_livre"] and not r["lotado"]
    monkeypatch.setitem(f.FONTES, "vagas", lambda: [True, True, True])
    assert f.consultar_vagas()["lotado"]


def test_registrar_fonte_desconhecida():
    with pytest.raises(KeyError):
        f.registrar_fonte("clima", lambda: None)


# ---------------------------------------------------------------- voto
@pytest.mark.parametrize("idade,alf,codigo", [(15, True, "nao_pode"), (17, True, "facultativo"),
                                             (30, True, "obrigatorio"), (30, False, "facultativo"),
                                             (75, True, "facultativo"), ("17", True, "facultativo")])
def test_voto_valido(idade, alf, codigo):
    r = f.situacao_voto(idade, alf)
    assert r["ok"] and r["codigo"] == codigo and r["origem"] == "Constituição Federal (real)"


@pytest.mark.parametrize("idade", [-1, 200, "abc", "17 anos"])
def test_voto_invalido_nao_lanca(idade):
    r = f.situacao_voto(idade)
    assert r["ok"] is False and r["erro"]


# ---------------------------------------------------------------- energia
def test_energia_igual_ao_trabalho():
    r = f.simular_energia(10, 3)
    esperado = estimar_para_usuario(10, 3)
    assert r["ok"] and r["reais_mes_atual"] == esperado["reais_mes_atual"]
    assert r["a_economia_reais_mes"] == esperado["a_economia_reais_mes"]


@pytest.mark.parametrize("minutos,pessoas", [(0, 3), (90, 3), (10, 0), (10, 40), ("dez", 3)])
def test_energia_invalida_nao_lanca(minutos, pessoas):
    r = f.simular_energia(minutos, pessoas)
    assert r["ok"] is False and r["erro"]


# ---------------------------------------------------------------- consumidor
def test_consumidor_golpe_pix():
    r = f.buscar_consumidor("Caí num golpe do Pix, o que faço?")
    assert r["encontrou"] and "Pix" in r["titulo"] and r["origem"] == "gov.br/Procon (real)"


def test_consumidor_nao_encontrou_mostra_categorias():
    r = f.buscar_consumidor("previsão do tempo")
    assert r["ok"] and not r["encontrou"] and r["categorias"]


def test_consumidor_recusa_dado_pessoal():
    assert f.buscar_consumidor("meu email é a@b.com")["ok"] is False


# ---------------------------------------------------------------- serviços
def test_servicos_por_termo_e_sem_termo():
    r = f.listar_servicos("saude")
    assert r["total"] >= 2 and all(s["categoria"] == "Saúde" for s in r["servicos"])
    assert f.listar_servicos("vacinação")["servicos"][0]["titulo"] == "Vacinação de rotina"
    assert f.listar_servicos("")["total"] == 8
    assert f.listar_servicos("astronauta")["total"] == 0


def test_servicos_com_fonte_registrada(monkeypatch):
    from lista_encadeada import ListaEncadeada
    from servico import Servico
    lista = ListaEncadeada()
    lista.inserir_no_fim(Servico(1, "Castração de pets", "Saúde", "Mutirão", "Tutores", "CCZ", ""))
    monkeypatch.setitem(f.FONTES, "servicos", lambda: lista)
    assert [s["titulo"] for s in f.listar_servicos("pets")["servicos"]] == ["Castração de pets"]


# ---------------------------------------------------------------- frota
def test_frota_preserva_total():
    r = f.resumo_frota()
    assert r["ok"] and sum(r["atual"]) == r["total"] == sum(r["proposta"]) and len(r["regioes"]) == 4


# ---------------------------------------------------------------- serviços: busca por palavra (#36)
def test_listar_servicos_acha_por_qualquer_palavra_do_termo():
    r = f.listar_servicos("matrícula escola pública")
    assert r["total"] >= 1 and r["servicos"][0]["titulo"].startswith("Matrícula")


def test_listar_servicos_ordena_pelo_numero_de_palavras():
    r = f.listar_servicos("vacinação saúde")
    assert r["servicos"][0]["titulo"] == "Vacinação de rotina"


def test_listar_servicos_sem_termo_lista_todos_e_termo_sem_sentido_nao_acha():
    assert f.listar_servicos("")["total"] >= 8
    assert f.listar_servicos("castração")["total"] == 0


@pytest.mark.parametrize("termo", ["   ", "de da do", "?!"])
def test_listar_servicos_termo_sem_palavra_util_nao_quebra(termo):
    r = f.listar_servicos(termo)
    assert r["ok"] and isinstance(r["servicos"], list)
