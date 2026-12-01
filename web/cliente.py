"""
cliente.py - chamadas do totem e do painel à API da Central (Fase 3).

As telas só falam com a API (nunca importam os módulos dos trabalhos). A URL vem da
variável de ambiente API_URL (padrão http://127.0.0.1:8000). Qualquer falha vira ErroAPI
com uma mensagem simples: a tela mostra a mensagem, nunca um traceback.

Texto do usuário vai sempre no CORPO da requisição (POST), nunca na URL.
"""
import os

import httpx

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000").rstrip("/")
TEMPO_LIMITE = 10.0          # rotas sem IA respondem em menos de 1 s
TEMPO_LIMITE_AGENTE = 90.0   # /perguntar: o agente pode chamar o LLM 2 vezes (até 20 s cada, +1 tentativa)


class ErroAPI(Exception):
    """Falha ao falar com a API. A mensagem pode ser mostrada para quem usa a tela.
    `tecnico` explica a causa para quem cuida do totem (nunca tem dado da pessoa)."""

    def __init__(self, mensagem: str, tecnico: str = ""):
        super().__init__(mensagem)
        self.tecnico = tecnico


def _http() -> httpx.Client:
    """Cliente HTTP. Os testes trocam por um TestClient da própria API (sem servidor)."""
    return httpx.Client(base_url=API_URL, timeout=TEMPO_LIMITE)


def _pedir(metodo: str, caminho: str, tempo: float = TEMPO_LIMITE, **kwargs):
    try:
        with _http() as http:
            r = http.request(metodo, caminho, timeout=tempo, **kwargs)
    except httpx.TimeoutException:
        raise ErroAPI("A resposta está demorando mais que o normal. Tente de novo em instantes.",
                      f"A API não respondeu {caminho} em {tempo:.0f} s.") from None
    except httpx.HTTPError:
        raise ErroAPI("Não consegui falar com a Central agora. Tente de novo em instantes.",
                      f"A API não respondeu em {API_URL}. Ligue com: cd api && uvicorn main:app "
                      "(ou ajuste a variável API_URL).") from None
    if r.status_code == 422:
        detalhe = r.json().get("detail") if "json" in r.headers.get("content-type", "") else None
        raise ErroAPI(detalhe if isinstance(detalhe, str) else "Confira os dados informados.")
    if r.status_code == 404:
        raise ErroAPI("Não encontrado.")
    if r.status_code == 409:
        raise ErroAPI(r.json().get("detail", "Esse registro já existe."))
    if r.status_code >= 400:
        raise ErroAPI("A Central teve um problema. Tente de novo em instantes.")
    return r.json() if "json" in r.headers.get("content-type", "") else r.text


# ---------------------------------------------------------------- totem
def perguntar(mensagem: str) -> dict:
    return _pedir("POST", "/perguntar", tempo=TEMPO_LIMITE_AGENTE, json={"mensagem": mensagem})


def buscar(pergunta: str) -> dict:
    return _pedir("POST", "/buscar", json={"pergunta": pergunta})


def categorias_consumidor() -> list:
    return _pedir("GET", "/buscar/categorias")["categorias"]


def orientacoes_da_categoria(categoria: str) -> list:
    return _pedir("GET", f"/buscar/categorias/{categoria}")["orientacoes"]


def vagas() -> dict:
    return _pedir("GET", "/vagas")


def simular_energia(minutos: float, pessoas: int) -> dict:
    return _pedir("POST", "/energia/simular", json={"minutos": minutos, "pessoas": pessoas})


def frota() -> dict:
    return _pedir("GET", "/frota")


def voto(idade: str, alfabetizado: bool) -> dict:
    # a idade é só um número (não identifica ninguém) e a rota é GET por definição da Fase 1
    return _pedir("GET", "/regras/voto", params={"idade": idade, "alfabetizado": alfabetizado})


def registrar_atendimento(tema: str, tempo_s: float, tentativas: int, resolveu: bool,
                          nota: int, confianca: int | None = None) -> dict:
    return _pedir("POST", "/atendimentos", json={
        "tema": tema, "tempo_s": round(max(0.0, min(tempo_s, 3600.0)), 1),
        "tentativas": max(1, min(tentativas, 50)), "resolveu": resolveu,
        "confianca": confianca, "nota": nota})


# ---------------------------------------------------------------- painel
def indicadores() -> dict:
    return _pedir("GET", "/indicadores")


def servicos(ordenar_por: str = "id") -> list:
    return _pedir("GET", "/servicos", params={"ordenar_por": ordenar_por})["servicos"]


def categorias_servicos() -> list:
    return _pedir("GET", "/servicos/categorias")["categorias"]


def criar_servico(dados: dict) -> dict:
    return _pedir("POST", "/servicos", json=dados)


def atualizar_servico(id_servico: int, dados: dict) -> dict:
    return _pedir("PUT", f"/servicos/{id_servico}", json=dados)


def excluir_servico(id_servico: int) -> dict:
    return _pedir("DELETE", f"/servicos/{id_servico}")


def atendimentos_csv() -> str:
    return _pedir("GET", "/atendimentos/exportar.csv")


def enviar_leitura_vagas(ocupadas: list[bool]) -> dict:
    """Modo demonstração do painel: simula os sensores (a Fase 4 liga a Pico de verdade)."""
    token = os.environ.get("VAGAS_TOKEN")
    return _pedir("POST", "/vagas", json={"ocupadas": ocupadas},
                  headers={"X-Token": token} if token else None)


def placar_agente() -> dict:
    return _pedir("GET", "/indicadores/agente")
