"""
ferramentas.py - Fase 2: tools do agente. Chamam os módulos dos trabalhos direto, sem HTTP.

Cada ferramenta recebe só o necessário (nunca dado pessoal), devolve um dicionário simples
com "ok" e "origem", e não lança exceção para o agente: entrada inválida vira
{"ok": False, "erro": "..."} com uma mensagem em português simples.

Vagas e cadastro vivem em memória na API. Para o agente não depender da API, as duas
fontes são registráveis (registrar_fonte): sozinho, o agente diz "sem dados" nas vagas e lê
o catálogo de dados/catalogo_servicos.json (ou os 8 exemplos); dentro da API, ela registra
funções que leem o estado dela.
"""
import contextvars
import functools
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
for _pasta in ("busca", "cadastro", "energia", "frota", "iot", "regras"):
    if str(RAIZ / _pasta) not in sys.path:
        sys.path.append(str(RAIZ / _pasta))  # append: os módulos do agente têm prioridade

import frota as modelo_frota  # noqa: E402
import logica  # noqa: E402  (iot)
import voto as regras_voto  # noqa: E402
from algoritmos import pesquisar  # noqa: E402  (cadastro)
from assistente import LIMITE_MEDIA, Assistente  # noqa: E402  (busca)
from base_conhecimento import BaseConhecimento  # noqa: E402
from calculadora_energia import estimar_para_usuario  # noqa: E402
from dados_exemplo import gerar_servicos_exemplo  # noqa: E402
from lista_encadeada import ListaEncadeada  # noqa: E402
from servico import Servico  # noqa: E402

from base import normalizar  # noqa: E402  (agente)

CATALOGO = RAIZ / "dados" / "catalogo_servicos.json"
NOMES_VAGAS = ["Vaga 1", "Vaga 2", "Vaga 3 (PCD)"]


# ---------------------------------------------------------------- fontes registráveis
def _vagas_sem_api():
    return None  # sem a API não há leitura dos sensores


def _servicos_sem_api() -> ListaEncadeada:
    lista = ListaEncadeada()
    if CATALOGO.exists():
        for s in json.loads(CATALOGO.read_text(encoding="utf-8"))["servicos"]:
            lista.inserir_no_fim(Servico(s["id"], s["titulo"], s["categoria"], s["descricao"],
                                         s["publico_alvo"], s["canal"], s.get("horario", "")))
    else:
        for s in gerar_servicos_exemplo():
            lista.inserir_no_fim(s)
    return lista


FONTES = {"vagas": _vagas_sem_api, "servicos": _servicos_sem_api}


# Leitura fixa dos sensores usada SÓ na avaliação (juiz e pré-teste): vaga 1 livre,
# vaga 2 ocupada, vaga 3 (PCD) livre. Sem ela, as perguntas de vaga dariam sempre "sem dados".
CENARIO_AVALIACAO_VAGAS = [False, True, False]


def usar_cenario_de_avaliacao() -> None:
    registrar_fonte("vagas", lambda: list(CENARIO_AVALIACAO_VAGAS))


# Último resultado de ferramenta, por contexto (seguro com requisições simultâneas na API).
# O agente o devolve em "dados_ferramenta": é a fonte de verdade do juiz nas respostas de ferramenta.
ULTIMO_RESULTADO = contextvars.ContextVar("ultimo_resultado", default=None)


def _registra_resultado(funcao):
    @functools.wraps(funcao)
    def envolvida(*args, **kwargs):
        resultado = funcao(*args, **kwargs)
        ULTIMO_RESULTADO.set(resultado)
        return resultado
    return envolvida


def registrar_fonte(nome: str, funcao) -> None:
    """A API registra: "vagas" -> lista de 3 bools ou None; "servicos" -> ListaEncadeada."""
    if nome not in FONTES:
        raise KeyError(nome)
    FONTES[nome] = funcao


def _erro(mensagem: str, origem: str) -> dict:
    return {"ok": False, "erro": mensagem, "origem": origem}


# ---------------------------------------------------------------- as 6 ferramentas
@_registra_resultado
def consultar_vagas() -> dict:
    """Vagas do estacionamento da Central (3 vagas; a 3ª é PCD), pelo último envio dos sensores."""
    ocupadas = FONTES["vagas"]()
    if ocupadas is None:
        return {"ok": True, "sem_dados": True, "origem": "sensores"}
    livres = logica.contar_livres(ocupadas)
    return {"ok": True, "sem_dados": False, "origem": "sensores",
            "livres": livres, "total": len(ocupadas), "lotado": livres == 0,
            "pcd_livre": not ocupadas[logica.INDICE_PCD],
            "vagas": [{"nome": n, "ocupada": o} for n, o in zip(NOMES_VAGAS, ocupadas)]}


@_registra_resultado
def situacao_voto(idade: int, alfabetizado: bool = True) -> dict:
    """Se o voto é obrigatório, facultativo ou ainda não permitido. Recebe só idade e alfabetização."""
    origem = "Constituição Federal (real)"
    try:
        r = regras_voto.situacao_voto(idade, alfabetizado)
    except regras_voto.EntradaInvalida as erro:
        return _erro(str(erro), origem)
    return {"ok": True, "origem": origem, "idade": int(idade), "alfabetizado": bool(alfabetizado),
            "codigo": r["codigo"], "titulo": r["titulo"], "texto": r["texto"], "fonte": r["fonte"]}


@_registra_resultado
def simular_energia(minutos: float, pessoas: int) -> dict:
    """Gasto mensal do chuveiro elétrico e economia com banho curto (A) ou aquecedor solar (B)."""
    origem = "simulação (premissas Enel SP)"
    try:
        r = estimar_para_usuario(float(minutos), int(pessoas))
    except (TypeError, ValueError) as erro:
        texto = str(erro).replace("minutos deve", "O banho deve").replace("pessoas deve", "O número de pessoas deve")
        return _erro(texto + ".", origem)
    return {"ok": True, "origem": origem, "minutos": float(minutos), "pessoas": int(pessoas), **r}


_BASE_CONSUMIDOR = BaseConhecimento("data/base_conhecimento.json")  # caminho relativo à pasta busca/
_BASE_CONSUMIDOR.carregar()


@_registra_resultado
def buscar_consumidor(pergunta: str) -> dict:
    """Orientação ao consumidor (compras, bancos, golpes, Procon) pela busca por pontuação do trabalho."""
    origem = "gov.br/Procon (real)"
    if Assistente.contem_dado_pessoal(pergunta):  # regra do trabalho: '@' ou 8+ dígitos
        return _erro("A pergunta parece ter dado pessoal. Escreva sem CPF, e-mail ou telefone.", origem)
    validos = [(p, o) for p, o in _BASE_CONSUMIDOR.buscar(pergunta) if p >= LIMITE_MEDIA]
    if not validos:
        return {"ok": True, "encontrou": False, "origem": origem,
                "categorias": _BASE_CONSUMIDOR.categorias()}
    pontos, o = validos[0]
    return {"ok": True, "encontrou": True, "origem": origem, "confianca": Assistente.confianca(pontos),
            "titulo": o.titulo, "resposta": o.resposta, "documentos": o.documentos, "onde": o.onde,
            "fonte": o.fonte, "verificado_em": o.verificado_em}


# Palavras que não identificam um serviço ("tem serviço de vacinação na cidade?").
PALAVRAS_GENERICAS = set(normalizar(
    "servico servicos prefeitura central existe existem quero preciso fazer como onde quais qual "
    "tem algum alguma sobre para cidade bairro oferece oferecem").split())


def palavras_de_busca(texto: str) -> list:
    """Palavras com sentido (4+ letras, sem as genéricas), no singular simples e sem acento."""
    return [p for p in normalizar(texto).split() if len(p) >= 4 and p not in PALAVRAS_GENERICAS]


@_registra_resultado
def listar_servicos(termo: str = "") -> dict:
    """Serviços da Central com alguma palavra do termo no título, na categoria ou no público-alvo."""
    origem = "cadastro de serviços da Central (fictício)"
    lista = FONTES["servicos"]()
    termo = (termo or "").strip()
    palavras = palavras_de_busca(termo) or ([termo] if termo else [])
    achados, pontos = {}, {}
    for palavra in palavras:  # palavra por palavra: "matrícula escola pública" acha a matrícula
        for campo in ("titulo", "categoria", "publico_alvo"):
            for s in pesquisar(lista, campo, palavra):
                achados.setdefault(s.id, s)
                pontos.setdefault(s.id, set()).add(palavra)
    if not termo:
        achados = {s.id: s for s in lista}
    ordem = sorted(achados.values(), key=lambda s: -len(pontos.get(s.id, ())))  # mais palavras primeiro
    servicos = [{"id": s.id, "titulo": s.titulo, "categoria": s.categoria, "descricao": s.descricao,
                 "canal": s.canal, "horario": s.horario} for s in ordem]
    return {"ok": True, "origem": origem, "termo": termo, "total": len(servicos), "servicos": servicos[:5]}


@_registra_resultado
def resumo_frota() -> dict:
    """Ônibus por região hoje, quantos a demanda pede e a redistribuição proposta."""
    r = modelo_frota.resumo()
    return {"ok": True, "origem": "simulação (dados hipotéticos do enunciado)",
            "regioes": r["regioes"], "atual": r["atual"], "necessario": r["necessario"],
            "proposta": r["proposta"], "total": r["total"]}


FERRAMENTAS = {f.__name__: f for f in (consultar_vagas, situacao_voto, simular_energia,
                                       buscar_consumidor, listar_servicos, resumo_frota)}
