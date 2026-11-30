"""
polaridade.py - Fase 2: checagem de polaridade (Sim/Não) por código.

Voto: a verdade vem da ferramenta (código obrigatorio/facultativo/nao_pode) e da forma da
pergunta ("é obrigatório?" x "posso votar?"); a abertura é corrigida por código.

Fichas: conservador. Só olha pergunta de sim ou não cuja resposta do LLM COMEÇA com Sim/Não.
Acha na ficha a frase que mais compartilha palavras com a pergunta e lê a polaridade dela.
Se for clara e contrária à da resposta, o agente usa o modo offline (extrativo).
"""
import re

from auditor import linhas_da_ficha, radicais, simplificar

# Palavra interrogativa em QUALQUER ponto da mensagem: não é pergunta de sim ou não
# ("Tenho 55 anos. Por quanto tempo vale?"). O "que" solto fica de fora ("Tenho que levar?").
INTERROGATIVA = re.compile(r"\b(quanto|quanta|quantos|quantas|como|onde|quando|qual|quais|quem|"
                           r"o que|por que|porque|em que)\b")
NEGATIVA = re.compile(r"\bnao\b|\bnenhum|\bnunca\b|\bproibid|\bvedad")
POSITIVA = re.compile(r"\bobrigatori|\be permitid|\bpode\b|\bpodem\b|\bexigid|\bsim\b")
SOBRE_PAGAR = re.compile(r"\bpag|\bcust|\bcobr|\btaxa|\bpreco|\bvalor")
GRATUITO = re.compile(r"gratuit|isent|isencao|de graca")


def pergunta_sim_nao(pergunta: str) -> bool:
    t = simplificar(pergunta).strip(" ?!.")
    return bool(t) and not INTERROGATIVA.search(t)


def abertura(resposta: str) -> str:
    """'sim', 'nao' ou '' conforme a primeira palavra."""
    achou = re.match(r"\W*(\w+)", simplificar(resposta))
    palavra = achou.group(1) if achou else ""
    return palavra if palavra in ("sim", "nao") else ""


# ---------------------------------------------------------------- voto
def abertura_voto(pergunta: str, codigo: str) -> str:
    """'Sim.', 'Não.' ou '' para a pergunta sobre voto, dado o código da ferramenta."""
    t = simplificar(pergunta)
    if re.search(r"obrigat|sou obrigad|preciso votar|tenho que votar|devo votar", t):
        return "Sim." if codigo == "obrigatorio" else "Não."
    if re.search(r"posso votar|pode votar|posso tirar|ja posso|consigo votar", t):
        return "Não." if codigo == "nao_pode" else "Sim."
    return ""


def corrigir_abertura(resposta: str, certa: str) -> str:
    """Troca ou acrescenta 'Sim.'/'Não.' no início. Com certa vazia, não mexe."""
    if not certa:
        return resposta
    atual = abertura(resposta)
    if atual == simplificar(certa).strip(". "):
        return resposta
    if atual:  # começa com a palavra errada: tira "Sim"/"Não" e a pontuação que vem junto
        resposta = re.sub(r"^\W*\w+[\s.,;:!-]*", "", resposta, count=1)
    return f"{certa} {resposta[:1].upper()}{resposta[1:]}" if resposta else certa


# ---------------------------------------------------------------- fichas
def _frases(codigo: str) -> list:
    frases = []
    for linha in linhas_da_ficha(codigo):
        frases += [f for f in re.split(r"(?<=[.;])\s+", linha) if f.strip()]
    return frases


def polaridade_da_ficha(pergunta: str, fichas: list) -> str:
    """'sim', 'nao' ou '' (incerto) segundo a frase da ficha mais ligada à pergunta."""
    r_pergunta = radicais(pergunta)
    melhores, maior = [], 1  # precisa de pelo menos 2 palavras em comum
    for codigo in fichas:
        for frase in _frases(codigo):
            comum = len(r_pergunta & radicais(frase))
            if comum > maior:
                melhores, maior = [frase], comum
            elif comum == maior and comum > 1:
                melhores.append(frase)
    if len(melhores) != 1:
        return ""  # nenhuma ou empate: incerto
    frase = simplificar(melhores[0])
    negativa = bool(NEGATIVA.search(frase)) or (bool(SOBRE_PAGAR.search(simplificar(pergunta)))
                                                and bool(GRATUITO.search(frase)))
    positiva = bool(POSITIVA.search(frase)) and not NEGATIVA.search(frase)
    if negativa == positiva:
        return ""
    return "nao" if negativa else "sim"


def contradiz_a_ficha(pergunta: str, resposta: str, fichas: list) -> bool:
    if not fichas or not pergunta_sim_nao(pergunta):
        return False
    da_resposta = abertura(resposta)
    if not da_resposta:
        return False
    da_ficha = polaridade_da_ficha(pergunta, fichas)
    return bool(da_ficha) and da_ficha != da_resposta
