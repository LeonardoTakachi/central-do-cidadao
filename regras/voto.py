"""
voto.py - módulo de decisão lógica "Meu voto é obrigatório?" (Computer Science).

Implementa em Python o circuito simplificado do trabalho de Computer Science.

Entradas (1 = sim):
    A = tem 16 anos ou mais
    B = tem 18 anos ou mais
    C = tem mais de 70 anos
    D = é alfabetizado
Saídas:
    P = pode votar
    O = voto obrigatório

Expressões simplificadas (tabela-verdade + álgebra + Karnaugh, ver relatório):
    P = A
    O = B · C' · D
Combinações impossíveis (don't care): A'·B (18+ sem 16+) e B'·C (70+ sem 18+).

Regra original: Constituição Federal, art. 14, §1º (consultada em 13/11/2026).
"""

FONTE = "Constituição Federal, art. 14, §1º (consultada em 13/11/2026)"
AVISO = "Este assistente não é canal oficial. Confirme na Justiça Eleitoral."


class EntradaInvalida(ValueError):
    """Combinação de entradas que não pode acontecer ou idade fora da faixa."""


def combinacao_impossivel(a: bool, b: bool, c: bool) -> bool:
    """A'·B + B'·C : a 'lâmpada de entrada inválida' do circuito."""
    return (not a and b) or (not b and c)


def avaliar(a: bool, b: bool, c: bool, d: bool) -> tuple[bool, bool]:
    """Circuito simplificado: devolve (P, O). Recusa combinações impossíveis."""
    if combinacao_impossivel(a, b, c):
        raise EntradaInvalida("Combinação impossível de entradas (A'·B ou B'·C).")
    p = a
    o = b and (not c) and d
    return p, o


def regra_original(a: bool, b: bool, c: bool, d: bool) -> tuple[bool, bool]:
    """Regra escrita direto da Constituição, sem simplificar (usada nos testes)."""
    pode = a  # alistamento a partir dos 16 anos
    obrigatorio = pode and b and not c and d  # 18 a 70 anos e alfabetizado
    return pode, obrigatorio


def entradas_da_idade(idade: int, alfabetizado: bool) -> tuple[bool, bool, bool, bool]:
    """Converte idade e alfabetização nas variáveis A, B, C, D."""
    if isinstance(idade, bool) or not isinstance(idade, int):
        raise EntradaInvalida("A idade precisa ser um número inteiro.")
    if idade < 0 or idade > 130:
        raise EntradaInvalida("A idade precisa estar entre 0 e 130.")
    return idade >= 16, idade >= 18, idade > 70, bool(alfabetizado)


def situacao_voto(idade, alfabetizado: bool) -> dict:
    """
    Resposta pronta para o totem ou para o agente.
    Aceita idade como int ou texto ("17"). Nunca guarda a idade.
    """
    if isinstance(idade, str):
        texto = idade.strip()
        if not texto.isdecimal():
            raise EntradaInvalida("Digite a idade só com números.")
        idade = int(texto)
    a, b, c, d = entradas_da_idade(idade, alfabetizado)
    p, o = avaliar(a, b, c, d)
    if not p:
        codigo, titulo, texto = ("nao_pode", "Ainda não pode votar",
                                 "O título de eleitor pode ser tirado a partir dos 16 anos.")
    elif o:
        codigo, titulo, texto = ("obrigatorio", "Voto obrigatório",
                                 "De 18 a 70 anos, para quem é alfabetizado, o voto é obrigatório.")
    else:
        codigo, titulo, texto = ("facultativo", "Voto facultativo",
                                 "Você pode votar, mas não é obrigado.")
    return {"codigo": codigo, "titulo": titulo, "texto": texto,
            "entradas": {"A": a, "B": b, "C": c, "D": d}, "P": p, "O": o,
            "fonte": FONTE, "aviso": AVISO}


def tabela_verdade():
    """Gera as 16 linhas (A, B, C, D, P, O); None nas saídas = combinação impossível."""
    linhas = []
    for n in range(16):
        a, b, c, d = (bool(n >> 3 & 1), bool(n >> 2 & 1), bool(n >> 1 & 1), bool(n & 1))
        try:
            p, o = avaliar(a, b, c, d)
        except EntradaInvalida:
            p = o = None
        linhas.append((n, a, b, c, d, p, o))
    return linhas


def main():
    print("Meu voto é obrigatório?  (digite 0 para sair)")
    while True:
        idade = input("Sua idade: ").strip()
        if idade == "0":
            break
        alf = input("Sabe ler e escrever? (s/n): ").strip().lower()
        if alf not in ("s", "n"):
            print("Responda s ou n.\n")
            continue
        try:
            r = situacao_voto(idade, alf == "s")
        except EntradaInvalida as erro:
            print(f"{erro}\n")
            continue
        print(f"\n{r['titulo']}. {r['texto']}\nFonte: {r['fonte']}\n{r['aviso']}\n")


if __name__ == "__main__":
    main()
