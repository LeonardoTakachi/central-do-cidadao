"""
auditor.py - Fase 2: auditor por código das respostas do LLM sobre as fichas.

Genérico: não conhece o golden nem perguntas específicas. Trabalha só com o texto das
fichas usadas e o texto da resposta.

1. Fatos de cada linha da ficha (regex): valores (R$), prazos e durações ("3 dias úteis",
   "48 horas", "5 anos"), horários ("8h", "17h") e condições ("em caso de...", "só...",
   "exceto...", "a partir de...", "mediante...").
2. Linha usada = tem um fato que aparece na resposta, ou é a que mais compartilha
   palavras com a resposta (pelo menos 2).
3. Completar: se a linha usada tem fatos que faltam na resposta, acrescenta a linha inteira
   da ficha, citada ("Da ficha FC-05: ..."). Nunca parafraseia: não há como inventar.
4. Remover passos: item numerado ou com marcador na resposta só fica se tiver apoio na ficha
   (um fato da ficha, ou >= 60% das palavras de um item numerado da ficha, ou >= 2 palavras
   e >= 75% de uma linha de texto). Os itens que sobram são renumerados.
"""
import re
import unicodedata

from base import BASE

# Palavras que não servem de apoio: ligação, verbos de instrução e termos de toda ficha.
VAZIAS = set("""
a o e as os um uma uns umas de do da dos das em no na nos nas por para pelo pela pelos pelas com sem
que se ou ao aos à às é ser seu sua seus suas voce você pode podem deve devem ter tem há ha mais
menos muito pouco ja já ainda tambem também so só nao não sim isso esse essa este esta depois antes
acesse acessar escolha escolher informe informar indique indicar confirme confirmar aguarde aguardar
clique clicar selecione selecionar preencha preencher faca faça fazer va vá ir leve levar apresente
apresentar compareca compareça comparecer retire retirar solicite solicitar siga seguir use usar
central cidadao cidadão aurora ficha fonte verificado verificada versao versão opcao opção
caso partir exceto somente apenas mediante
""".split())

FATOS = [
    re.compile(r"r\$ ?\d[\d.]*(?:,\d{2})?"),                                                     # valores
    re.compile(r"\b\d+ (?:dias? uteis|dias?|horas?|anos?|meses|mes|minutos?|semanas?)\b"),      # prazos
    re.compile(r"\b\d{1,2}h(?:\d{2})?\b"),                                                      # horários
]
CONDICAO = re.compile(r"(?:\bso (?:e exigid[oa] )?)?\b(?:em caso de|exceto|somente|apenas|a partir de|mediante)"
                      r"\s+[^.;:()]+")
ITEM = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+")


def simplificar(texto: str) -> str:
    """Minúsculas, sem acento, sem negrito e com espaços comuns (U+202F etc.)."""
    t = unicodedata.normalize("NFD", texto.lower().replace("**", ""))
    t = "".join(" " if unicodedata.category(c) == "Zs" else c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"(\d)\s+h\b", r"\1h", t)       # "8 h" -> "8h"
    t = re.sub(r"r\$\s+", "r$ ", t)            # "R$  49" -> "r$ 49"
    return re.sub(r"[ \t]+", " ", t)


def radicais(texto: str) -> set:
    """Radical simples (5 primeiras letras) das palavras que carregam sentido."""
    palavras = re.findall(r"[a-z0-9]+", simplificar(texto))
    return {p[:5] for p in palavras if len(p) >= 3 and p not in VAZIAS and not p.isdigit()}


def fatos(linha: str) -> list:
    t = simplificar(linha)
    achados = [m.group(0).strip() for p in FATOS for m in p.finditer(t)]
    achados += [m.group(0).strip() for m in CONDICAO.finditer(t)]
    return list(dict.fromkeys(achados))  # sem repetir, na ordem


def fato_presente(fato: str, resposta: str) -> bool:
    if fato in simplificar(resposta):
        return True
    if CONDICAO.fullmatch(fato):  # condição: basta a maior parte das palavras dela
        r = radicais(fato)
        return bool(r) and len(r & radicais(resposta)) / len(r) >= 0.6
    return False


def linhas_da_ficha(codigo: str) -> list:
    """Linhas com conteúdo (sem título, palavras-chave e fonte)."""
    saida = []
    for linha in BASE[codigo]["texto"].splitlines():
        limpa = linha.replace("**", "").strip()
        if not limpa or limpa.startswith("#") or limpa.startswith(("Palavras-chave", "Fonte:")):
            continue
        saida.append(limpa)
    return saida


# ---------------------------------------------------------------- 1. completar
def _linhas_usadas(resposta: str, codigo: str) -> list:
    linhas = linhas_da_ficha(codigo)
    usadas = [l for l in linhas if any(fato_presente(f, resposta) for f in fatos(l))]
    r_resp = radicais(resposta)
    pontuadas = sorted(((len(radicais(l) & r_resp), l) for l in linhas), key=lambda x: -x[0])
    if pontuadas and pontuadas[0][0] >= 2 and pontuadas[0][1] not in usadas:
        usadas.append(pontuadas[0][1])
    return usadas


def completar(resposta: str, fichas: list) -> tuple[str, list]:
    acrescimos = []
    for codigo in fichas:
        for linha in _linhas_usadas(resposta, codigo):
            faltando = [f for f in fatos(linha) if not fato_presente(f, resposta)]
            if faltando:
                acrescimos.append((codigo, ITEM.sub("", linha), faltando))
    if not acrescimos:
        return resposta, []
    texto = resposta.rstrip() + "\n\n" + "\n".join(f"Da ficha {c}: {l}" for c, l, _ in acrescimos)
    return texto, [{"ficha": c, "linha": l, "faltava": f} for c, l, f in acrescimos]


# ---------------------------------------------------------------- 2. remover passos sem apoio
def _tem_apoio(item: str, fichas: list) -> bool:
    r_item = radicais(item)
    for codigo in fichas:
        linhas = linhas_da_ficha(codigo)
        if any(fato_presente(f, item) for l in linhas for f in fatos(l) if not CONDICAO.fullmatch(f)):
            return True
        for linha in linhas:
            comum = len(r_item & radicais(linha))
            if not r_item:
                continue
            if ITEM.match(linha) and comum / len(r_item) >= 0.6:
                return True
            if comum >= 2 and comum / len(r_item) >= 0.75:
                return True
    return False


def remover_passos(resposta: str, fichas: list) -> tuple[str, list]:
    removidos, saida, numero = [], [], 0
    for linha in resposta.splitlines():
        if ITEM.match(linha):
            if not _tem_apoio(ITEM.sub("", linha), fichas):
                removidos.append(linha.strip())
                continue
            if re.match(r"^\s*\d+[.)]", linha):  # renumera os itens que ficaram
                numero += 1
                linha = re.sub(r"^(\s*)\d+([.)])", rf"\g<1>{numero}\g<2>", linha)
        else:
            numero = 0 if linha.strip() == "" and numero and saida and not ITEM.match(saida[-1]) else numero
        saida.append(linha)
    return "\n".join(saida), removidos


def auditar(resposta: str, fichas: list) -> tuple[str, dict]:
    """Remove passos sem apoio e completa fatos que faltam. Devolve (texto, relatório)."""
    if not fichas:
        return resposta, {"completou": [], "removeu": []}
    texto, removidos = remover_passos(resposta, fichas)
    texto, completados = completar(texto, fichas)
    return texto, {"completou": completados, "removeu": removidos}
