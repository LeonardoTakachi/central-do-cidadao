"""
formatar.py - Fase 2: modo sem LLM das ferramentas.

Para cada domínio do roteador: tira os argumentos do texto (regex, sem IA), chama a
ferramenta e monta a resposta em português simples, sempre com a fonte. Se faltar um
argumento, pede só ele (ex.: a idade, nunca a data de nascimento).

O texto recebido é o texto_seguro: dados pessoais já foram ocultados pelo proteger.
"""
import json
import re

import ferramentas as f
from base import BASE, buscar_fichas, normalizar
from polaridade import abertura_voto

# Chaves passam pelo mesmo normalizar do texto ("duas" vira "dua", "três" vira "tre").
NUMEROS_ESCRITOS = {normalizar(k): v for k, v in {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "quatro": 4, "cinco": 5,
    "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10}.items()}
_NUM = r"(\d{1,3}|" + "|".join(NUMEROS_ESCRITOS) + r")"


def _numero(valor: str) -> int:
    return int(valor) if valor.isdigit() else NUMEROS_ESCRITOS[valor]


def _primeiro(padroes: list, texto: str):
    for p in padroes:
        achou = re.search(p, texto)
        if achou:
            return _numero(achou.group(1))
    return None


def data_br(valor: str) -> str:
    """'2026-11-06' -> '06/11/2026' (o formato ISO seria ocultado como número longo)."""
    achou = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", valor or "")
    return f"{achou.group(3)}/{achou.group(2)}/{achou.group(1)}" if achou else valor


def _reais(valor) -> str:
    return f"R$ {valor:,.0f}".replace(",", ".")


# ---------------------------------------------------------------- argumentos
def extrair_idade(texto: str):
    """Só "17 anos", "tenho 17" ou "idade 17". Nunca calcula idade a partir de data."""
    t = normalizar(texto)
    return _primeiro([_NUM + r" ano\b", r"tenho " + _NUM + r"\b", r"idade (?:de )?" + _NUM + r"\b"], t)


def extrair_alfabetizado(texto: str) -> bool:
    t = normalizar(texto)
    return not re.search(r"analfabet|nao sei ler|nao sabe ler|nao alfabetizad|nao sou alfabetizad", t)


def extrair_energia(texto: str):
    """(minutos, pessoas); cada um pode vir None."""
    t = normalizar(texto)
    minutos = _primeiro([_NUM + r" ?min", r"banho de " + _NUM + r"\b"], t)
    pessoas = _primeiro([r"somo " + _NUM + r"\b", _NUM + r" pessoa", r"moram " + _NUM + r"\b",
                         r"casa (?:com|de) " + _NUM + r"\b"], t)
    return minutos, pessoas


# ---------------------------------------------------------------- domínios
# Regra geral, da mesma lógica do regras/voto.py (Constituição, art. 14). Um teste confere
# esta frase contra o módulo nas idades-limite, para nunca divergir dele.
REGRA_GERAL_VOTO = ("Pela Constituição, o voto é obrigatório dos 18 aos 70 anos para quem é alfabetizado, "
                    "e facultativo aos 16 e 17 anos, para maiores de 70 anos e para analfabetos.")


def linhas_fc03_sem_idade() -> list:
    """Campos da FC-03 que a Constituição não cobre (custo, prazo, agendamento, documentos).
    Fica fora toda linha com "anos": a idade vem só da ferramenta, nunca dois critérios."""
    linhas, documentos, em_documentos = [], [], False
    for linha in BASE["FC-03"]["texto"].splitlines():
        limpa = linha.replace("**", "").strip()
        if linha.startswith("**"):
            em_documentos = limpa.startswith("Documentos")
            if em_documentos or "anos" in limpa or not any(
                    limpa.startswith(c) for c in ("Custo", "Prazo", "Agendamento")):
                continue
            linhas.append(limpa)
        elif em_documentos and re.match(r"\d+\.", limpa) and "anos" not in limpa:
            documentos.append(re.sub(r"^\d+\.\s*", "", limpa).rstrip("."))
    if documentos:
        linhas.append("Documentos: " + "; ".join(documentos) + ".")
    return linhas


def _voto(texto: str):
    idade = extrair_idade(texto)
    if idade is None:
        return "Para dizer se o seu voto é obrigatório, preciso só da sua idade. Qual é? Escreva só o número (ex.: 17).", [], "Constituição Federal (real)"
    r = f.situacao_voto(idade, extrair_alfabetizado(texto))
    if not r["ok"]:
        return r["erro"] + " Escreva só a idade em anos (ex.: 17).", [], r["origem"]
    abertura = abertura_voto(texto, r["codigo"])  # depende da pergunta: "é obrigatório?" x "posso votar?"
    partes = [f"{abertura} Com {idade} anos: {r['titulo'].lower()}. {r['texto']}".strip(),
              REGRA_GERAL_VOTO, f"Fonte: {r['fonte']}."]
    fichas = []
    if "FC-03" in buscar_fichas(texto):  # sobre o título: só o que a Constituição não cobre
        extras = linhas_fc03_sem_idade()
        if extras:
            partes.append("Sobre o título de eleitor, na ficha da Central (Aurora, fictícia, "
                          f"FC-03, verificada em {BASE['FC-03']['verificado_em']}):\n- " + "\n- ".join(extras))
            fichas = ["FC-03"]
    return "\n\n".join(partes), fichas, r["origem"]


def _energia(texto: str):
    minutos, pessoas = extrair_energia(texto)
    falta = [n for n, v in (("quantos minutos dura o banho", minutos), ("quantas pessoas moram na casa", pessoas)) if v is None]
    if falta:
        return ("Para calcular o gasto do chuveiro, me diga " + " e ".join(falta)
                + ". Exemplo: \"banho de 10 minutos, somos 3\"."), [], "simulação (premissas Enel SP)"
    r = f.simular_energia(minutos, pessoas)
    if not r["ok"]:
        return r["erro"], [], r["origem"]
    i1, i2 = r["b_investimento"]
    p1, p2 = r["b_payback_anos"]
    texto_resposta = (
        f"Com banho de {minutos:g} minutos para {pessoas} pessoa(s), o chuveiro gasta cerca de "
        f"{r['kwh_mes_atual']} kWh e {_reais(r['reais_mes_atual'])} por mês.\n\n"
        f"- Banho de {r['a_minutos']:g} minutos: economia de {_reais(r['a_economia_reais_mes'])} por mês "
        f"({r['a_economia_pct']}%).\n"
        f"- Aquecedor solar: economia de {_reais(r['b_economia_reais_mes'])} por mês ({r['b_economia_pct']}%), "
        f"investimento de {_reais(i1)} a {_reais(i2)}, retorno em {p1:g} a {p2:g} anos.\n\n"
        "Fonte: simulação com premissas de São Paulo (Enel SP); não é conta real. "
        "Confira a Tarifa Social de Energia Elétrica com a sua distribuidora.")
    return texto_resposta, [], r["origem"]


def _vagas(texto: str):
    r = f.consultar_vagas()
    if r["sem_dados"]:
        return "Ainda não recebemos dados dos sensores do estacionamento. Tente de novo em instantes.", [], r["origem"]
    pcd = "A vaga PCD está livre." if r["pcd_livre"] else "A vaga PCD está ocupada."
    if r["lotado"]:
        geral = "LOTADO! Nenhuma vaga livre no momento."
    else:
        geral = f"Há {r['livres']} vaga(s) livre(s) de {r['total']}."
    ordem = [pcd, geral] if "pcd" in normalizar(texto) else [geral, pcd]
    return " ".join(ordem) + "\n\nFonte: sensores do estacionamento da Central (último envio).", [], r["origem"]


def _consumidor(texto: str):
    r = f.buscar_consumidor(texto)
    if not r["ok"]:
        return r["erro"], [], r["origem"]
    if not r["encontrou"]:
        return ("Não encontrei uma orientação para essa dúvida de consumidor. Temas que eu conheço: "
                + ", ".join(r["categorias"]) + "."), [], r["origem"]
    partes = [f"{r['titulo']}\n\n{r['resposta']}"]
    if r.get("documentos"):
        partes.append("O que ter em mãos: " + "; ".join(r["documentos"]) + ".")
    if r.get("onde"):
        partes.append("Onde: " + r["onde"])
    partes.append(f"Fonte: {r['fonte']} (verificado em {data_br(r['verificado_em'])}).")
    return "\n\n".join(partes), [], r["origem"]


PALAVRAS_GENERICAS = set(normalizar(
    "servico servicos prefeitura central existe existem quero preciso fazer como onde quais qual "
    "tem algum alguma sobre para cidade bairro oferece oferecem").split())


def _servicos(texto: str):
    termos = [p for p in normalizar(texto).split() if len(p) >= 4 and p not in PALAVRAS_GENERICAS]
    achados = {}
    for termo in termos:
        for s in f.listar_servicos(termo)["servicos"]:
            achados.setdefault(s["id"], s)
    if achados:
        lista = list(achados.values())[:5]
        cabeca = "Encontrei no cadastro de serviços da Central:"
    else:
        lista = f.listar_servicos("")["servicos"]
        cabeca = "Não achei esse serviço no cadastro. Alguns serviços da Central:" if termos else "Serviços da Central:"
    linhas = [f"- {s['titulo']} ({s['categoria']}): {s['descricao']} Onde: {s['canal']}."
              + (f" Horário: {s['horario']}." if s["horario"] else "") for s in lista]
    return cabeca + "\n" + "\n".join(linhas) + "\n\nFonte: cadastro de serviços da Central (fictício).", [], "cadastro de serviços da Central (fictício)"


def _transporte(texto: str):
    r = f.resumo_frota()
    def linha(valores):
        return ", ".join(f"{reg} {v}" for reg, v in zip(r["regioes"], valores))
    return ("Não tenho linhas nem horários de ônibus. Tenho a distribuição da frota por região "
            f"({r['total']} ônibus):\n\n- Hoje: {linha(r['atual'])}.\n- Pela demanda: {linha(r['necessario'])}.\n"
            f"- Proposta de redistribuição: {linha(r['proposta'])}.\n\n"
            "Fonte: simulação com dados hipotéticos do enunciado."), [], r["origem"]


DOMINIOS_COM_FERRAMENTA = {"voto": _voto, "energia": _energia, "vagas": _vagas,
                           "consumidor": _consumidor, "servicos": _servicos, "transporte": _transporte}


def responder_com_ferramenta(dominio: str, texto: str) -> dict:
    """{"resposta", "fichas", "origem", "dados_ferramenta"} para um domínio com ferramenta, sem LLM."""
    f.ULTIMO_RESULTADO.set(None)
    resposta, fichas, origem = DOMINIOS_COM_FERRAMENTA[dominio](texto)
    dados = f.ULTIMO_RESULTADO.get()
    return {"resposta": resposta, "fichas": fichas, "origem": origem,
            "dados_ferramenta": json.dumps(dados, ensure_ascii=False) if dados else ""}
