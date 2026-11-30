"""Testes da lógica do monitor de vagas (sem hardware). Rodar na pasta iot/:  python -m pytest tests -q"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import logica as lg  # noqa: E402


def test_ocupacao_pelo_limite():
    assert lg.vaga_ocupada(30) and not lg.vaga_ocupada(50) and not lg.vaga_ocupada(120)
    assert not lg.vaga_ocupada(None)  # sensor sem eco não fecha a cancela


def test_media_ignora_falhas():
    assert lg.media([40, None, 60]) == 50
    assert lg.media([None, None]) is None


def test_lotado_fecha_cancela():
    assert lg.angulo_cancela(0) == lg.CANCELA_FECHADA
    assert lg.angulo_cancela(2) == lg.CANCELA_ABERTA
    assert lg.textos_display(0)[0] == "LOTADO!"
    assert lg.textos_display(3)[0] == "Vagas livres: 3"


def test_alerta_so_quando_pcd_e_ocupada():
    assert lg.alerta_pcd([False, False, False], [False, False, True])
    assert not lg.alerta_pcd([False, False, True], [True, False, True])


def test_status_e_json_valido():
    linha = lg.status_json([False, True, False])
    dados = json.loads(linha.removeprefix("STATUS "))
    assert dados == {"vagas": [1, 0, 1], "livres": 2, "pcd_livre": True, "cancela": "aberta"}
