"""
formatar.py - Fase 2: respostas das ferramentas montadas por código.

Toda resposta de ferramenta tem 3 partes:
- abertura: uma frase curta, sem números. No modo sem IA é escrita aqui; no modo com IA, o LLM
  escreve só esta frase (ferramenta_llm.py) e nunca reescreve números;
- bloco: todos os campos principais do resultado, formatados em pt-BR (R$ 45,00, 6,1 anos);
- rodapé: a fonte e, no voto, os itens da FC-03 sem idade.
O bloco e o rodapé são os mesmos nos dois modos.

Modo sem IA: tira os argumentos do texto (regex, sem IA), chama a ferramenta e usa a abertura
daqui. Se faltar um argumento, pede só ele (ex.: a idade, nunca a data de nascimento).

O texto recebido é o texto_seguro: dados pessoais já foram ocultados pelo proteger.
"""
import json
import re

import ferramentas as f
from base import BASE, buscar_fichas, normalizar
from polaridade import abertura_vagas, abertura_voto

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


def reais(valor) -> str:
    """45 -> 'R$ 45,00'; 2300 -> 'R$ 2.300,00'."""
    return "R$ " + f"{float(valor):,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def numero_br(valor) -> str:
    """6.1 -> '6,1'; 8.0 -> '8'; 44 -> '44'."""
    return f"{float(valor):g}".replace(".", ",")


def _plural(n: int, um: str, varios: str) -> str:
    return f"{n} {um if n == 1 else varios}"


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


# ---------------------------------------------------------------- partes da resposta
def partes(origem: str, abertura: str = "", bloco: str = "", rodape: str = "", fichas=None) -> dict:
    return {"abertura": abertura, "bloco": bloco, "rodape": rodape, "fichas": fichas or [], "origem": origem}


def montar(p: dict, frase: str = None) -> str:
    """Junta abertura (ou a frase do LLM), bloco e rodapé. "Sim."/"Não." ficam na linha do bloco."""
    abertura = p["abertura"] if frase is None else frase
    if abertura in ("Sim.", "Não.") and p["bloco"]:
        return "\n\n".join(x for x in (f"{abertura} {p['bloco']}", p["rodape"]) if x)
    return "\n\n".join(x for x in (abertura, p["bloco"], p["rodape"]) if x)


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


def partes_voto(r: dict, texto: str) -> dict:
    bloco = f"Com {r['idade']} anos: {r['titulo'].lower()}. {r['texto']}".strip() + "\n\n" + REGRA_GERAL_VOTO
    rodape, fichas = f"Fonte: {r['fonte']} (real).", []
    if "FC-03" in buscar_fichas(texto):  # sobre o título: só o que a Constituição não cobre
        extras = linhas_fc03_sem_idade()
        if extras:
            rodape += ("\n\nSobre o título de eleitor, na ficha da Central (Aurora, fictícia, "
                       f"FC-03, verificada em {BASE['FC-03']['verificado_em']}):\n- " + "\n- ".join(extras))
            fichas = ["FC-03"]
    abertura = abertura_voto(texto, r["codigo"])  # "Sim."/"Não." conforme "é obrigatório?" x "posso votar?"
    return partes(r["origem"], abertura, bloco, rodape, fichas)


def partes_energia(r: dict, texto: str) -> dict:
    i1, i2 = r["b_investimento"]
    p1, p2 = r["b_payback_anos"]
    bloco = (
        f"- Hoje (banho de {numero_br(r['minutos'])} minutos, {_plural(r['pessoas'], 'pessoa', 'pessoas')}): "
        f"cerca de {numero_br(r['kwh_mes_atual'])} kWh e {reais(r['reais_mes_atual'])} por mês.\n"
        f"- Banho de {numero_br(r['a_minutos'])} minutos: economia de {reais(r['a_economia_reais_mes'])} "
        f"por mês ({r['a_economia_pct']}%).\n"
        f"- Aquecedor solar: economia de {reais(r['b_economia_reais_mes'])} por mês ({r['b_economia_pct']}%), "
        f"investimento de {reais(i1)} a {reais(i2)} e retorno em {numero_br(p1)} a {numero_br(p2)} anos.")
    rodape = ("Fonte: simulação com premissas de São Paulo (Enel SP); não é conta real. "
              "Confira a Tarifa Social de Energia Elétrica com a sua distribuidora.")
    return partes(r["origem"], "Simulação do gasto com o chuveiro elétrico:", bloco, rodape)


def partes_vagas(r: dict, texto: str) -> dict:
    if r["sem_dados"]:
        return partes(r["origem"], "Ainda não recebemos dados dos sensores do estacionamento. "
                                   "Tente de novo em instantes.")
    pcd = "livre" if r["pcd_livre"] else "ocupada"
    if "pcd" in normalizar(texto):
        abertura = f"A vaga PCD está {pcd}."
    elif r["lotado"]:
        abertura = "O estacionamento está lotado."
    else:
        abertura = "Há vaga livre no estacionamento."
    certa = abertura_vagas(texto, r)  # "está lotado?" -> "Não."; "tem vaga PCD livre?" -> "Sim."
    abertura = f"{certa} {abertura}" if certa else abertura
    bloco = (f"- Vagas livres: {r['livres']} de {r['total']}" + (" (LOTADO!)" if r["lotado"] else "") + ".\n"
             f"- Vaga PCD: {pcd}.")
    return partes(r["origem"], abertura, bloco, "Fonte: sensores do estacionamento da Central (último envio).")


def partes_consumidor(r: dict, texto: str) -> dict:
    if not r["encontrou"]:
        return partes(r["origem"], "Não encontrei uma orientação para essa dúvida de consumidor. "
                                   "Temas que eu conheço: " + ", ".join(r["categorias"]) + ".")
    blocos = [f"{r['titulo']}\n\n{r['resposta']}"]
    if r.get("documentos"):
        blocos.append("O que ter em mãos: " + "; ".join(r["documentos"]) + ".")
    if r.get("onde"):
        blocos.append("Onde: " + r["onde"])
    rodape = f"Fonte: {r['fonte']} (verificado em {data_br(r['verificado_em'])})."
    return partes(r["origem"], "", "\n\n".join(blocos), rodape)


def partes_servicos(r: dict, texto: str) -> dict:
    if r.get("nao_achou"):
        abertura = "Não achei esse serviço no cadastro. Alguns serviços da Central:"
    elif r["termo"]:
        abertura = "Encontrei no cadastro de serviços da Central:"
    else:
        abertura = "Serviços da Central:"
    bloco = "\n".join(f"- {s['titulo']} ({s['categoria']}): {s['descricao']} Onde: {s['canal']}."
                      + (f" Horário: {s['horario']}." if s["horario"] else "") for s in r["servicos"])
    return partes(r["origem"], abertura, bloco, "Fonte: cadastro de serviços da Central (fictício).")


# Pergunta sobre linha, horário, destino ou ponto: isso o módulo de frota não tem.
PERGUNTA_DE_LINHA = re.compile(r"\blinha|\bhorari|\b(?:qual|que|quai) onibu|\bvai (?:para|pro|pra|ate)\b"
                               r"|\bpassa\b|\bponto\b")


def partes_transporte(r: dict, texto: str) -> dict:
    def linha(valores):
        return ", ".join(f"{reg} {v}" for reg, v in zip(r["regioes"], valores))
    t = normalizar(texto)
    i = next((i for i, reg in enumerate(r["regioes"]) if re.search(rf"\b{normalizar(reg)}\b", t)), None)
    blocos = []
    if i is not None:  # a região perguntada vem primeiro
        blocos.append(f"- {r['regioes'][i]}: {r['atual'][i]} ônibus hoje; pela demanda, seriam necessários "
                      f"{r['necessario'][i]}.")
    blocos.append(f"- Total: {r['total']} ônibus.\n- Hoje: {linha(r['atual'])}.\n"
                  f"- Pela demanda: {linha(r['necessario'])}.\n- Proposta de redistribuição: {linha(r['proposta'])}.")
    if PERGUNTA_DE_LINHA.search(t):  # a limitação é a resposta: o LLM não escreve outra frase
        abertura = "Não tenho linhas nem horários de ônibus. Tenho a distribuição da frota por região:"
        return {**partes(r["origem"], abertura, "\n".join(blocos),
                         "Fonte: simulação com dados hipotéticos do enunciado."), "abertura_fixa": True}
    if i is not None:
        abertura = f"Frota de ônibus da região {r['regioes'][i]} (dados hipotéticos):"
    else:
        abertura = "Distribuição da frota de ônibus por região (dados hipotéticos):"
    return partes(r["origem"], abertura, "\n".join(blocos), "Fonte: simulação com dados hipotéticos do enunciado.")


PARTES = {"voto": partes_voto, "energia": partes_energia, "vagas": partes_vagas,
          "consumidor": partes_consumidor, "servicos": partes_servicos, "transporte": partes_transporte}


# ---------------------------------------------------------------- modo sem IA: argumentos do texto
def _voto(texto: str) -> dict:
    origem = "Constituição Federal (real)"
    idade = extrair_idade(texto)
    if idade is None:
        return partes(origem, "Para dizer se o seu voto é obrigatório, preciso só da sua idade. "
                              "Qual é? Escreva só o número (ex.: 17).")
    r = f.situacao_voto(idade, extrair_alfabetizado(texto))
    if not r["ok"]:
        return partes(r["origem"], r["erro"] + " Escreva só a idade em anos (ex.: 17).")
    return partes_voto(r, texto)


def _energia(texto: str) -> dict:
    origem = "simulação (premissas Enel SP)"
    minutos, pessoas = extrair_energia(texto)
    falta = [n for n, v in (("quantos minutos dura o banho", minutos), ("quantas pessoas moram na casa", pessoas)) if v is None]
    if falta:
        return partes(origem, "Para calcular o gasto do chuveiro, me diga " + " e ".join(falta)
                      + ". Você pode escrever, por exemplo: \"banho de 10 minutos, somos 3\".")
    r = f.simular_energia(minutos, pessoas)
    if not r["ok"]:
        return partes(r["origem"], r["erro"])
    return partes_energia(r, texto)


def _vagas(texto: str) -> dict:
    return partes_vagas(f.consultar_vagas(), texto)


def _consumidor(texto: str) -> dict:
    r = f.buscar_consumidor(texto)
    if not r["ok"]:
        return partes(r["origem"], r["erro"])
    return partes_consumidor(r, texto)


def _servicos(texto: str) -> dict:
    termos = f.palavras_de_busca(texto)
    r = f.listar_servicos(" ".join(termos)) if termos else f.listar_servicos("")
    if not r["total"]:  # nada com essas palavras: mostra alguns serviços e diz que não achou
        r = {**f.listar_servicos(""), "nao_achou": True}
        f.ULTIMO_RESULTADO.set(r)
    return partes_servicos(r, texto)


def _transporte(texto: str) -> dict:
    return partes_transporte(f.resumo_frota(), texto)


DOMINIOS_COM_FERRAMENTA = {"voto": _voto, "energia": _energia, "vagas": _vagas,
                           "consumidor": _consumidor, "servicos": _servicos, "transporte": _transporte}


def dados_para_o_juiz(dominio: str, resultado: dict, texto: str) -> dict:
    """Resultado da ferramenta com os extras que a resposta mostra (no voto: a regra geral da
    Constituição e os itens da FC-03 sem idade). É a fonte de verdade do juiz, igual nos dois modos."""
    conteudo = dict(resultado)
    if "verificado_em" in conteudo:  # '2026-11-06' seria ocultado como número longo no revisar
        conteudo["verificado_em"] = data_br(conteudo["verificado_em"])
    if dominio == "voto" and resultado.get("ok"):
        conteudo["regra_geral"] = REGRA_GERAL_VOTO  # a idade vem só daqui (Constituição)
        if "FC-03" in buscar_fichas(texto):
            conteudo["titulo_de_eleitor_ficha_FC-03"] = {
                "origem": "ficha da Central (Aurora, fictícia)",
                "verificada_em": BASE["FC-03"]["verificado_em"],
                "itens": linhas_fc03_sem_idade(),
            }
    return conteudo


def responder_com_ferramenta(dominio: str, texto: str) -> dict:
    """{"resposta", "fichas", "origem", "dados_ferramenta"} para um domínio com ferramenta, sem LLM."""
    f.ULTIMO_RESULTADO.set(None)
    p = DOMINIOS_COM_FERRAMENTA[dominio](texto)
    dados = f.ULTIMO_RESULTADO.get()
    return {"resposta": montar(p), "fichas": p["fichas"], "origem": p["origem"],
            "dados_ferramenta": json.dumps(dados_para_o_juiz(dominio, dados, texto), ensure_ascii=False)
            if dados else ""}
