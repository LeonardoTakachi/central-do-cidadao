"""
roteador.py - Fase 2: decide o domínio da pergunta, sem IA.

Regra (explicável, como a busca do base.py):
1. Cada domínio tem uma lista de termos. Os de "documentos" vêm das próprias fichas
   (as mesmas palavras-chave da busca), mais alguns extras abaixo.
2. Especificidade de um termo = número de palavras ("vaga de emprego" = 3, "vaga" = 1).
3. Vence o domínio do termo mais específico que aparece na pergunta.
4. Se dois domínios empatam no termo mais específico, o resultado é "ambiguo": o agente
   pergunta ao usuário qual dos dois (sem chamar o LLM).
5. Nenhum termo encontrado: "fora_do_escopo".

O texto analisado é o texto_seguro (depois do proteger): dados pessoais já foram ocultados.
"""
from base import BASE, normalizar

NOMES = {
    "documentos": "documentos pessoais (RG, CPF, CNH, título, certidões, carteira de trabalho)",
    "consumidor": "direitos do consumidor (compras, bancos, golpes)",
    "energia": "gasto de energia (chuveiro, conta de luz)",
    "vagas": "vagas do estacionamento",
    "voto": "se o seu voto é obrigatório",
    "servicos": "serviços da prefeitura (saúde, escola, assistência social)",
    "transporte": "ônibus e transporte",
}

# Termos além das palavras-chave das fichas. "vaga de emprego" fica em documentos
# (carteira de trabalho, FC-04) e, por ter 3 palavras, vence o "tem vaga" do estacionamento.
EXTRAS_DOCUMENTOS = ["vaga de emprego", "documento", "carteira de trabalho digital"]

TERMOS = {
    "consumidor": [
        "consumidor", "direito do consumidor", "procon", "reclamar da empresa", "reclamacao",
        "golpe", "golpe do pix", "golpe no pix", "cai num golpe", "cai no golpe", "fraude",
        "pix errado", "pix por engano", "recebi um pix", "conta no banco", "conta no meu nome",
        "banco", "emprestimo", "dinheiro esquecido", "valores a receber",
        "compra", "compra pela internet", "compra online", "devolver compra", "loja", "produto",
        "produto com defeito", "defeito", "garantia", "entrega", "nao chegou",
        "cobranca", "cobranca indevida", "cobrado", "nome sujo", "negativado", "serasa", "spc",
    ],
    "energia": [
        "energia", "conta de luz", "luz", "chuveiro", "chuveiro eletrico", "banho",
        "minutos de banho", "aquecedor", "aquecedor solar", "energia solar", "placa solar",
        "kwh", "tarifa social", "consumo de energia", "gasto de energia", "eletricidade",
    ],
    "vagas": [
        "vaga", "tem vaga", "vaga pcd", "vaga de idoso", "vaga para idoso", "vaga livre",
        "estacionamento", "estacionar", "onde estacionar", "pcd", "lotado",
    ],
    "voto": [
        "voto obrigatorio", "voto e obrigatorio", "votar e obrigatorio", "obrigatorio votar",
        "obrigado a votar", "preciso votar", "tenho que votar", "posso votar", "meu voto",
        "voto facultativo", "idade para votar",
    ],
    "servicos": [
        "servico", "servicos da prefeitura", "cadunico", "cadastro unico", "matricula", "escola",
        "vacina", "vacinacao", "posto de saude", "ubs", "dentista", "odontologico", "bpc",
        "beneficio", "bolsa familia", "programa social", "assistencia social", "mutirao",
        "limpeza do bairro",
    ],
    "transporte": [
        "onibus", "linha de onibus", "ponto de onibus", "horario do onibus", "transporte",
        "transporte publico", "frota", "passagem", "terminal", "metro",
    ],
}


def _termos_documentos() -> list:
    termos = set(EXTRAS_DOCUMENTOS)
    for ficha in BASE.values():
        termos.update(ficha["chaves_norm"])
    return sorted(termos)


def _montar() -> dict:
    """{domínio: [(termo_normalizado, especificidade)]}."""
    todos = {"documentos": _termos_documentos(), **TERMOS}
    return {d: sorted({(normalizar(t), len(normalizar(t).split())) for t in ts if normalizar(t)})
            for d, ts in todos.items()}


DICIONARIO = _montar()


def rotear(texto: str) -> dict:
    """
    {"dominio": ..., "termo": termo vencedor, "candidatos": {domínio: (termo, especificidade)},
     "opcoes": [dois domínios] só quando "ambiguo"}.
    """
    alvo = f" {normalizar(texto)} "
    candidatos = {}
    for dominio, termos in DICIONARIO.items():
        achados = [(esp, termo) for termo, esp in termos if f" {termo} " in alvo]
        if achados:
            esp, termo = max(achados)  # o termo mais específico deste domínio
            candidatos[dominio] = (termo, esp)
    if not candidatos:
        return {"dominio": "fora_do_escopo", "termo": "", "candidatos": {}}
    topo = max(esp for _, esp in candidatos.values())
    lideres = sorted(d for d, (_, esp) in candidatos.items() if esp == topo)
    if len(lideres) > 1:
        return {"dominio": "ambiguo", "termo": "", "candidatos": candidatos, "opcoes": lideres[:2]}
    return {"dominio": lideres[0], "termo": candidatos[lideres[0]][0], "candidatos": candidatos}


def pergunta_de_desempate(opcoes: list) -> str:
    a, b = (NOMES[o] for o in opcoes)
    return f"Sua pergunta é sobre {a} ou sobre {b}? Responda com uma das duas opções."
