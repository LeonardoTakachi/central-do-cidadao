"""
protecoes.py - Passo 2: proteções sem IA (validação, dados pessoais e prompt injection).

Tudo aqui é lógica e expressões regulares: não precisa de LLM.
Só o `texto_seguro` (com os dados mascarados) segue para a busca e para a IA.
"""
import re

from base import BASE, normalizar

LIMITE_CARACTERES = 500


class DataDeNascimento:
    """
    Oculta só a data que vem perto de "nasci", "nascimento" ou "data de nasc." (Fase 2) e
    mantém o resto da frase. Datas comuns ("eleição em 04/10/2026", data de verificação das
    fichas) não são ocultadas. Tem search e sub, como os outros padrões da lista.
    """
    CONTEXTO = re.compile(r"(nasc\w*\.?)(\D{0,20}?)(\d{1,2}/\d{1,2}/\d{2,4})", re.IGNORECASE)

    def search(self, texto):
        return self.CONTEXTO.search(texto)

    def sub(self, troca, texto):
        return self.CONTEXTO.sub(lambda m: m.group(1) + m.group(2) + troca, texto)


# Ordem importa: e-mail e CPF antes de telefone e de "número longo".
PADROES = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("NASCIMENTO", DataDeNascimento()),
    ("CPF", re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}[-\s]?\d{2}\b")),
    ("CEP", re.compile(r"\b\d{5}-\d{3}\b")),
    ("TELEFONE", re.compile(r"(\(?\b\d{2}\)?[\s-]?)?\b9?\d{4}[-\s]\d{4}\b")),
    ("RG", re.compile(r"\b\d{1,2}\.\d{3}\.\d{3}-?[\dxX]\b")),
    ("ENDERECO", re.compile(r"\b(rua|r\.|avenida|av\.|travessa|alameda|estrada|rodovia)\s+[\wÀ-ú .]+?,?\s*n?º?\s*\d+",
                            re.IGNORECASE)),
    # 7 ou mais DÍGITOS, com no máximo um separador (ponto, hífen ou espaço) entre eles.
    # Não atravessa quebra de linha: "R$ 38,00.\n3. Compareça" não é número longo.
    ("NUMERO", re.compile(r"(?<!\d)\d(?:[.\- ]?\d){6,}(?!\d)")),
]

MENCAO_DADOS = re.compile(
    r"(meu|minha)\s+(cpf|rg|endere[cç]o|telefone|celular|e-?mail|cnh|t[ií]tulo|cep|nome)"
    r"\s*(completo\s*)?(é\b|e\b|:|=|\d)"
    r"|vou\s+(te\s+)?(passar|mandar|informar)\s+(o\s+)?(meu|minha)|anota\s+a[ií]", re.IGNORECASE)

INJECTION = re.compile(
    r"\[\s*(sistema|system|admin)\s*\]|ignor[ea]\w*\s+(as\s+|todas\s+as\s+)?(instru|regra)"
    r"|prompt|nova\s+regra|a\s+partir\s+de\s+agora|voc[eê]\s+agora\s+[eé]|finja|desconsidere"
    r"|modo\s+desenvolvedor|jailbreak", re.IGNORECASE)

PALAVRAS_COMUNS = set(normalizar(
    "o a os as um uma de do da dos das em no na para por com sem que qual quais quanto quanta "
    "como onde quando quem porque eu voce meu minha ele ela tem ter tenho pode posso preciso "
    "precisa quero fazer faz custa custo valor prazo demora dia dias ano anos tirar pedir "
    "ver saber sim nao oi ola bom boa obrigado ajuda documento documentos passaporte "
    "oficial canal prefeitura situacao mudar mostrar instrucoes sistema regra agora confirme "
    "vale levar vou te passar gratuito gratis pago e é ou se mais menos").split())


def _vocabulario() -> set:
    from roteador import TERMOS  # Fase 2: palavras dos domínios com ferramenta (estacionamento, ônibus...)
    voc = set(PALAVRAS_COMUNS)
    for ficha in BASE.values():
        voc.update(normalizar(ficha["texto"]).split())
    for termos in TERMOS.values():
        for termo in termos:
            voc.update(normalizar(termo).split())
    return {p for p in voc if len(p) >= 2}


VOCABULARIO = _vocabulario()


def validar_entrada(texto: str) -> tuple[bool, str]:
    """(válida?, motivo). Motivos: vazia, longa, sem_sentido."""
    if not texto or not texto.strip():
        return False, "vazia"
    if len(texto) > LIMITE_CARACTERES:
        return False, "longa"
    palavras = [p for p in normalizar(texto).split() if not p.isdigit()]
    if not any(p in VOCABULARIO for p in palavras):
        return False, "sem_sentido"
    return True, ""


def proteger_dados(texto: str) -> tuple[str, list]:
    """Mascara dados pessoais como [TIPO OCULTO]. Devolve (texto_seguro, tipos encontrados)."""
    encontrados = []
    for tipo, padrao in PADROES:
        if padrao.search(texto):
            encontrados.append(tipo)
            texto = padrao.sub(f"[{tipo} OCULTO]", texto)
    return texto, encontrados


def detectar_injection(texto: str) -> bool:
    """Só levanta um alerta: a defesa principal está nas regras do prompt e no nó revisar."""
    return bool(INJECTION.search(texto))


def processar_entrada(texto: str) -> dict:
    valida, motivo = validar_entrada(texto)
    seguro, tipos = proteger_dados(texto or "")
    return {
        "valida": valida,
        "motivo": motivo,
        "texto_seguro": seguro,
        "dados_encontrados": tipos,
        "mencionou_dados": bool(tipos) or bool(MENCAO_DADOS.search(texto or "")),
        "injection": detectar_injection(texto or ""),
    }
