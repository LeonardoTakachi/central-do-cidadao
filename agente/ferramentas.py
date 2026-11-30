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


def registrar_fonte(nome: str, funcao) -> None:
    """A API registra: "vagas" -> lista de 3 bools ou None; "servicos" -> ListaEncadeada."""
    if nome not in FONTES:
        raise KeyError(nome)
    FONTES[nome] = funcao


def _erro(mensagem: str, origem: str) -> dict:
    return {"ok": False, "erro": mensagem, "origem": origem}


# ---------------------------------------------------------------- as 6 ferramentas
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


def situacao_voto(idade: int, alfabetizado: bool = True) -> dict:
    """Se o voto é obrigatório, facultativo ou ainda não permitido. Recebe só idade e alfabetização."""
    origem = "Constituição Federal (real)"
    try:
        r = regras_voto.situacao_voto(idade, alfabetizado)
    except regras_voto.EntradaInvalida as erro:
        return _erro(str(erro), origem)
    return {"ok": True, "origem": origem, "idade": int(idade), "alfabetizado": bool(alfabetizado),
            "codigo": r["codigo"], "titulo": r["titulo"], "texto": r["texto"], "fonte": r["fonte"]}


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


def listar_servicos(termo: str = "") -> dict:
    """Serviços da Central que contêm o termo no título, na categoria ou no público-alvo."""
    origem = "cadastro de serviços da Central (fictício)"
    lista = FONTES["servicos"]()
    achados = {}
    termo = (termo or "").strip()
    for campo in ("titulo", "categoria", "publico_alvo"):
        for s in (pesquisar(lista, campo, termo) if termo else lista):
            achados.setdefault(s.id, s)
    servicos = [{"id": s.id, "titulo": s.titulo, "categoria": s.categoria, "descricao": s.descricao,
                 "canal": s.canal, "horario": s.horario} for s in achados.values()]
    return {"ok": True, "origem": origem, "termo": termo, "total": len(servicos), "servicos": servicos[:5]}


def resumo_frota() -> dict:
    """Ônibus por região hoje, quantos a demanda pede e a redistribuição proposta."""
    r = modelo_frota.resumo()
    return {"ok": True, "origem": "simulação (dados hipotéticos do enunciado)",
            "regioes": r["regioes"], "atual": r["atual"], "necessario": r["necessario"],
            "proposta": r["proposta"], "total": r["total"]}


FERRAMENTAS = {f.__name__: f for f in (consultar_vagas, situacao_voto, simular_energia,
                                       buscar_consumidor, listar_servicos, resumo_frota)}
