"""
base.py - Passo 1: base de conhecimento (fichas FC-01 a FC-07) e busca por palavras-chave.

Decisão (mantida do trabalho de Prompt & AI): busca simples, explicável e determinística.
Embeddings seriam exagero para 7 fichas.
"""
import math
import re
import unicodedata
from pathlib import Path

PASTA_FICHAS = Path(__file__).resolve().parent / "fichas"

# A FC-07 não tem palavras-chave na ficha: termos definidos à mão.
PALAVRAS_FC07 = [
    "horario", "marcar horario", "sabado", "domingo", "feriado", "funciona", "abre",
    "agendamento", "agendar", "terceiro", "outra pessoa", "procuracao", "filho", "filha",
    "menor", "crianca", "sozinho", "pagamento", "pagar", "pix", "boleto", "prioritario",
    "prioridade", "idoso", "gestante", "deficiencia", "libras", "interprete", "privacidade",
]


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, sem pontuação e com singular simples (remove o 's' final)."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = texto.replace("ª", "a").replace("º", "o")
    texto = re.sub(r"[^a-z0-9\[\] ]", " ", texto)
    palavras = [p[:-1] if len(p) > 3 and p.endswith("s") else p for p in texto.split()]
    return " ".join(palavras)


def _ler_ficha(caminho: Path) -> dict:
    texto = caminho.read_text(encoding="utf-8")
    codigo = caminho.name[:5]
    titulo = texto.splitlines()[0].lstrip("# ").strip()
    achou = re.search(r"\*\*Palavras-chave:\*\*\s*(.+)", texto)
    chaves = [c.strip() for c in achou.group(1).split(",")] if achou else list(PALAVRAS_FC07)
    data = re.search(r"versão de (\d{2}/\d{2}/\d{4})", texto)
    return {"codigo": codigo, "titulo": titulo, "palavras_chave": chaves,
            "chaves_norm": sorted({normalizar(c) for c in chaves if normalizar(c)}),
            "verificado_em": data.group(1) if data else "", "texto": texto}


def carregar_base(pasta: Path = PASTA_FICHAS) -> dict:
    """Dicionário {código: ficha}, uma entrada por ficha FC-xx."""
    return {f["codigo"]: f for f in map(_ler_ficha, sorted(pasta.glob("FC-*.md")))}


BASE = carregar_base()


def _idf(base: dict) -> dict:
    """Palavra-chave que aparece em muitas fichas (ex.: 'segunda via') pesa menos."""
    n = len(base)
    df = {}
    for ficha in base.values():
        for chave in ficha["chaves_norm"]:
            df[chave] = df.get(chave, 0) + 1
    return {c: math.log((n + 1) / (q + 1)) + 1 for c, q in df.items()}


IDF = _idf(BASE)


# Palavra-chave presente em 3 ou mais fichas (ex.: "segunda via") é genérica:
# ajuda a desempatar, mas sozinha não traz uma ficha.
IDF_GENERICO = math.log((len(BASE) + 1) / 4) + 1
PESO_GENERICO = 0.3


def pontuar(pergunta_norm: str, ficha: dict) -> float:
    alvo = f" {pergunta_norm} "
    pontos = 0.0
    for chave in ficha["chaves_norm"]:
        if f" {chave} " in alvo:
            peso = 2.0 if " " in chave else 1.0
            idf = IDF.get(chave, 1.0)
            if idf <= IDF_GENERICO:
                peso *= PESO_GENERICO
            pontos += peso * idf
    return pontos


def buscar_fichas(pergunta: str, base: dict = BASE, minimo_relativo=0.45, maximo=2) -> list:
    """
    Fichas com pelo menos 45% da pontuação da melhor, no máximo 2.
    Lista vazia = pergunta fora do escopo.
    """
    p = normalizar(pergunta)
    pontuadas = sorted(((pontuar(p, f), c) for c, f in base.items()), reverse=True)
    if not pontuadas or pontuadas[0][0] == 0:
        return []
    melhor = pontuadas[0][0]
    return [c for pts, c in pontuadas if pts > 0 and pts >= minimo_relativo * melhor][:maximo]
