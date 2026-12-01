"""
auditor.py - Fase 2: auditor por código das respostas do LLM sobre as fichas.

Genérico: não conhece o golden nem perguntas específicas. Trabalha só com o texto das
fichas usadas e o texto da resposta.

1. Fatos de cada linha da ficha (regex): valores (R$), prazos e durações ("3 dias úteis",
   "48 horas", "5 anos"), horários ("8h", "17h") e condições ("em caso de...", "só...",
   "exceto...", "a partir de...", "mediante...").
2. Linha usada = tem um fato que aparece na resposta, ou é a que mais compartilha
   palavras com a resposta (pelo menos 2), ou tem uma palavra da resposta que só ela tem
   na ficha (sem contar as palavras da pergunta, que o LLM costuma repetir).
3. Completar: acrescenta a linha inteira da ficha, citada ("Da ficha FC-05: ..."), quando
   a linha usada tem fatos que faltam na resposta ou quando menos da metade das palavras
   dela aparece na resposta (ex.: "paga por guia gerada no portal", "em PDF").
   Se a resposta traz um fato da linha (ex.: "R$ 49,00"), a frase da ficha com esse fato
   precisa ter pelo menos 75% das outras palavras na resposta (senão falta o "em PDF").
   Passos numerados só contam pelos fatos. Nunca parafraseia: não há como inventar.
   Campos principais: se a resposta usa 2 ou mais dos campos Custo, Prazo e Agendamento,
   os que faltam entram também (ex.: "Agendamento: não é necessário").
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
PASSO = re.compile(r"^\s*\d+[.)]\s+")
ROTULO = re.compile(r"^\s*(?:[-*•]\s+)?([^:,]{2,45}):\s*")  # "Custo:"; com vírgula é conteúdo ("Pelo portal, em PDF:")
CAMPOS_PRINCIPAIS = ("custo", "prazo", "agendamento")
FONTE = re.compile(r"^\W*fonte\W*:")
COBERTURA_MINIMA = 0.5
COBERTURA_FRASE_COM_FATO = 0.75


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
def rotulo(linha: str) -> str:
    """'Custo: ...' -> 'custo'; linha sem rótulo -> ''."""
    achou = ROTULO.match(linha)
    return simplificar(achou.group(1)).strip() if achou else ""


def conteudo(linha: str) -> str:
    """A linha sem marcador e sem rótulo: o rótulo ("Custo:") não precisa estar na resposta."""
    return ROTULO.sub("", ITEM.sub("", linha), count=1)


def cobertura(linha: str, resposta: str) -> float:
    """Fração das palavras com sentido da linha que aparecem na resposta. Os fatos (valores,
    prazos, horários) saem da conta: já são conferidos um a um e inflariam a cobertura."""
    texto = simplificar(conteudo(linha))
    for padrao in FATOS:
        texto = padrao.sub(" ", texto)
    r = radicais(texto)
    return len(r & radicais(resposta)) / len(r) if r else 1.0


def _linhas_usadas(resposta: str, codigo: str, pergunta: str = "") -> list:
    linhas = linhas_da_ficha(codigo)
    usadas = [l for l in linhas if any(fato_presente(f, resposta) for f in fatos(l))]
    r_resp = radicais(resposta)
    pontuadas = sorted(((len(radicais(l) & r_resp), l) for l in linhas), key=lambda x: -x[0])
    if pontuadas and pontuadas[0][0] >= 2 and pontuadas[0][1] not in usadas:
        usadas.append(pontuadas[0][1])
    # palavra exclusiva: só esta linha da ficha a tem. Não contam as palavras da pergunta, as do
    # título da ficha nem as das linhas de fonte ("Fonte: FC-01 (RG – segunda via)").
    sem_fonte = " ".join(l for l in resposta.splitlines() if not FONTE.match(simplificar(l)))
    proprias = radicais(sem_fonte) - radicais(pergunta) - radicais(BASE[codigo]["titulo"])
    por_linha = [radicais(conteudo(l)) for l in linhas]
    for linha, r_linha in zip(linhas, por_linha):
        exclusivas = r_linha - set().union(*(r for r in por_linha if r is not r_linha))
        if exclusivas & proprias and linha not in usadas:
            usadas.append(linha)
    return [l for l in linhas if l in usadas]  # na ordem da ficha


def _falta(linha: str, resposta: str) -> list:
    """O que falta da linha: fatos ausentes, ou a linha toda se a cobertura for baixa."""
    if linha.rstrip().endswith(":"):  # cabeçalho ("Documentos necessários:"): nada a completar
        return []
    faltando = [f for f in fatos(linha) if not fato_presente(f, resposta)]
    if faltando or PASSO.match(linha):
        return faltando
    if cobertura(linha, resposta) < COBERTURA_MINIMA:
        return ["linha: " + simplificar(conteudo(linha))[:60]]
    for frase in re.split(r"(?<=[.;])\s+", linha):  # a frase cujo número a resposta citou
        if any(fato_presente(f, resposta) for f in fatos(frase)) and \
                cobertura(frase, resposta) < COBERTURA_FRASE_COM_FATO:
            return ["frase: " + simplificar(conteudo(frase))[:60]]
    return []


def completar(resposta: str, fichas: list, pergunta: str = "") -> tuple[str, list]:
    acrescimos = []
    for codigo in fichas:
        usadas = _linhas_usadas(resposta, codigo, pergunta)
        campos = {rotulo(l): l for l in linhas_da_ficha(codigo) if rotulo(l) in CAMPOS_PRINCIPAIS}
        if len([l for l in usadas if l in campos.values()]) >= 2:  # resposta completa: todos os campos
            usadas += [l for l in campos.values() if l not in usadas]
        for linha in usadas:
            faltando = _falta(linha, resposta)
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


def auditar(resposta: str, fichas: list, pergunta: str = "") -> tuple[str, dict]:
    """Remove passos sem apoio e completa o que falta. Devolve (texto, relatório)."""
    if not fichas:
        return resposta, {"completou": [], "removeu": []}
    texto, removidos = remover_passos(resposta, fichas)
    texto, completados = completar(texto, fichas, pergunta)
    return texto, {"completou": completados, "removeu": removidos}
