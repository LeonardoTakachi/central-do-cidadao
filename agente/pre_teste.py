"""
pre_teste.py - pré-teste do agente antes de gastar cota com o juiz.

Roda as mensagens do golden no agente (sem juiz) e confere por código os termos
obrigatórios de cada pergunta, que ficam em termos_obrigatorios.csv (separado do golden;
não muda a régua do juiz). Pega regressões baratas, como "Não." no início de um
"quanto custa?" ou a exceção "roubo ou furto" que sumiu.

Grava cada resposta em resultados/pre_teste.csv (uma linha por pergunta e rodada, gravada
na hora), para analisar uma falha sem gerar a resposta de novo.

Colunas de termos_obrigatorios.csv (comparação sem maiúsculas e sem acentos):
  comeca_com      primeira palavra da resposta (alternativas com |)
  nao_comeca_com  primeira palavra proibida (alternativas com |)
  contem          grupos separados por ; e cada grupo com alternativas separadas por |
                  (ex.: "extravio;roubo|furto" = tem "extravio" E tem "roubo" ou "furto")
  nao_contem      termos proibidos (alternativas com |)

Uso:  GROQ_API_KEY=... python pre_teste.py [rodadas]     (padrão: 2 rodadas)
Sai com código 1 se alguma pergunta falhar em alguma rodada, e com código 2 se a cota do
Groq acabar no meio (para na hora: respostas do offline não valem como pré-teste).
"""
import csv
import os
import re
import sys
import unicodedata
from pathlib import Path

PASTA = Path(__file__).resolve().parent
GOLDEN = PASTA / "golden.csv"
TERMOS = PASTA / "termos_obrigatorios.csv"
SAIDA = PASTA / "resultados" / "pre_teste.csv"
COLUNAS = ["rodada", "id", "tipo", "passou", "falhas", "modo", "dominio", "plano_b", "erro_llm", "resposta"]


def simplificar(texto: str) -> str:
    """
    Minúsculas, sem acentos e com espaços comuns; a pontuação fica ("38,00" continua "38,00").
    O LLM usa espaços especiais entre número e unidade (U+202F em "10 dias", U+00A0):
    todo espaço Unicode (categoria Zs) vira espaço comum. Horário "8 h" vira "8h" (igual ao auditor).
    """
    sem_acento = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(" " if unicodedata.category(c) == "Zs" else c
                    for c in sem_acento if unicodedata.category(c) != "Mn")
    return re.sub(r"(\d) h\b", r"\1h", texto)


def _alternativas(campo: str) -> list[str]:
    return [simplificar(a.strip()) for a in campo.split("|") if a.strip()]


def ler_termos(caminho: Path = TERMOS) -> dict:
    termos = {}
    for linha in csv.DictReader(open(caminho, encoding="utf-8")):
        termos[linha["id"]] = {
            "comeca_com": _alternativas(linha["comeca_com"]),
            "nao_comeca_com": _alternativas(linha["nao_comeca_com"]),
            "contem": [_alternativas(g) for g in linha["contem"].split(";") if g.strip()],
            "nao_contem": _alternativas(linha["nao_contem"]),
        }
    return termos


def primeira_palavra(texto: str) -> str:
    achou = re.search(r"\w+", simplificar(texto))
    return achou.group(0) if achou else ""


def conferir(resposta: str, regra: dict) -> list[str]:
    """Lista do que faltou (vazia = passou)."""
    texto, inicio = simplificar(resposta), primeira_palavra(resposta)
    falhas = []
    if regra["comeca_com"] and inicio not in regra["comeca_com"]:
        falhas.append(f"começa com '{inicio}', esperado {'/'.join(regra['comeca_com'])}")
    if inicio in regra["nao_comeca_com"]:
        falhas.append(f"começa com '{inicio}' (não deveria)")
    for grupo in regra["contem"]:
        if not any(t in texto for t in grupo):
            falhas.append("falta " + "|".join(grupo))
    for t in regra["nao_contem"]:
        if t in texto:
            falhas.append(f"não deveria ter '{t}'")
    return falhas


def cota_esgotada(erro: str) -> bool:
    return bool(re.search(r"\b429\b|rate limit|tokens per day", erro or "", re.IGNORECASE))


def rodar(rodadas: int = 2, saida: Path = SAIDA) -> int:
    import agente
    from ferramentas import usar_cenario_de_avaliacao
    usar_cenario_de_avaliacao()  # vagas: a mesma leitura fixa do juiz
    if agente.LLM is None:
        print("Aviso: sem GROQ_API_KEY, o pré-teste roda no modo offline.")
    golden = list(csv.DictReader(open(GOLDEN, encoding="utf-8")))
    termos = ler_termos()
    faltando = [l["id"] for l in golden if l["id"] not in termos]
    if faltando:
        raise SystemExit(f"Sem termos obrigatórios para: {', '.join(faltando)}")
    acertos = {l["id"]: 0 for l in golden}
    motivos = {l["id"]: [] for l in golden}
    saida.parent.mkdir(exist_ok=True)
    with open(saida, "w", encoding="utf-8", newline="") as arquivo:
        gravador = csv.DictWriter(arquivo, fieldnames=COLUNAS)
        gravador.writeheader()
        for n in range(1, rodadas + 1):
            print(f"\nRodada {n}/{rodadas}")
            for linha in golden:
                out = agente.responder(linha["mensagem"])
                if cota_esgotada(out.get("erro_llm", "")):
                    print(f"\nCota do Groq esgotada no #{linha['id']} da rodada {n}: "
                          "pré-teste interrompido. Rode de novo mais tarde.")
                    return 2
                falhas = conferir(out["resposta"], termos[linha["id"]])
                if out.get("erro_llm"):
                    falhas.append("LLM falhou, resposta do offline: " + out["erro_llm"][:120])
                if falhas:
                    motivos[linha["id"]].append(f"rodada {n}: " + "; ".join(falhas))
                else:
                    acertos[linha["id"]] += 1
                gravador.writerow({"rodada": n, "id": linha["id"], "tipo": linha["tipo"],
                                   "passou": not falhas, "falhas": "; ".join(falhas), "modo": out["modo"],
                                   "dominio": out.get("dominio", ""), "plano_b": out.get("plano_b", ""),
                                   "erro_llm": out.get("erro_llm", "")[:300], "resposta": out["resposta"]})
                arquivo.flush()  # grava na hora: se a cota acabar no meio, o que rodou fica salvo
                print(f"  #{linha['id']:>2} {'ok   ' if not falhas else 'FALHA'} ({out['modo']})"
                      + (f"  {'; '.join(falhas)}" if falhas else ""))
    print("\nResumo por pergunta (rodadas que passaram):")
    for i, a in acertos.items():
        if a < rodadas:
            print(f"  #{i:>2} {a}/{rodadas}  " + " | ".join(motivos[i]))
    estaveis = sum(a == rodadas for a in acertos.values())
    print(f"\nPré-teste: {estaveis}/{len(golden)} perguntas passaram em todas as {rodadas} rodadas.")
    return 0 if estaveis == len(golden) else 1


if __name__ == "__main__":
    sys.exit(rodar(int(sys.argv[1]) if len(sys.argv) > 1 else 2))
