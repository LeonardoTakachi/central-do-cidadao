"""
frota.py - Mobilidade urbana: gestão da frota de ônibus (Modelagem Matemática e Computacional).

Etapa 1: recuperar a distribuição atual da frota (sistema linear 4x4).
Etapa 2: estimar a necessidade de cada região e redistribuir a frota com uma
         transformação linear que preserva o total e não gera valores negativos.

Dados hipotéticos do enunciado (Global Solution - CitizenTech).
Variáveis: x = [N, S, L, O] = ônibus nas regiões Norte, Sul, Leste e Oeste.
"""
import numpy as np

REGIOES = ("Norte", "Sul", "Leste", "Oeste")

# ---------------------------------------------------------------- Relatório I
# N + S + L + O = 72
# N + 2S + O    = 76
# S + 2L        = 52
# N + L + 2O    = 76
A = np.array([[1, 1, 1, 1],
              [1, 2, 0, 1],
              [0, 1, 2, 0],
              [1, 0, 1, 2]], dtype=float)
b = np.array([72, 76, 52, 76], dtype=float)

# ---------------------------------------------------------------- Relatório II
PASSAGEIROS = np.array([560, 760, 720, 840], dtype=float)
CAPACIDADE = 40


def analisar_sistema(A=A, b=b) -> dict:
    """Classifica o sistema pelo Teorema de Rouché-Capelli e resolve se for SPD."""
    posto_a = np.linalg.matrix_rank(A)
    posto_ab = np.linalg.matrix_rank(np.column_stack([A, b]))
    n = A.shape[1]
    if posto_a != posto_ab:
        tipo = "SI"  # sistema impossível
    elif posto_a == n:
        tipo = "SPD"  # possível e determinado: solução única
    else:
        tipo = "SPI"  # infinitas soluções
    det = float(np.linalg.det(A))
    solucao = np.linalg.solve(A, b) if tipo == "SPD" else None
    return {"posto_A": int(posto_a), "posto_Ab": int(posto_ab), "det": det,
            "tipo": tipo, "solucao": solucao}


def distribuicao_atual() -> np.ndarray:
    """Etapa 1 (e): resolve o sistema e devolve inteiros (a solução é exata)."""
    x = analisar_sistema()["solucao"]
    inteiro = np.rint(x)
    assert np.allclose(x, inteiro), "a solução deveria ser inteira"
    return inteiro.astype(int)


def verificar(x) -> bool:
    """Etapa 1 (f): confere se a distribuição satisfaz todos os registros."""
    return bool(np.allclose(A @ np.asarray(x, dtype=float), b))


def necessidade() -> np.ndarray:
    """Etapa 2 (a): ônibus necessários = passageiros / capacidade, arredondado para cima."""
    return np.ceil(PASSAGEIROS / CAPACIDADE).astype(int)


def desequilibrio(atual, necessario) -> np.ndarray:
    """Etapa 2 (b): positivo = falta ônibus; negativo = sobra."""
    return np.asarray(necessario) - np.asarray(atual)


def matriz_redistribuicao(atual=None) -> np.ndarray:
    """
    Etapa 2 (c, d, e): política de redistribuição como transformação linear T(x) = M x.

    Política proposta pela equipe: cada região que tem sobra cede ônibus para as
    regiões com falta, na proporção da sua própria frota; regiões com falta não cedem.
    M[i, j] = fração da frota da região j que passa a atender a região i.

    Com a frota atual [12, 20, 16, 24] e a necessidade [14, 19, 18, 21]:
      - Sul cede 1 de 20 ônibus (1/20) ao Norte;
      - Oeste cede 3 de 24 (3/24): 1 ao Norte e 2 ao Leste;
      - Norte e Leste ficam com toda a sua frota.
    """
    atual = distribuicao_atual() if atual is None else np.asarray(atual)
    falta = np.clip(desequilibrio(atual, necessidade()), 0, None)
    sobra = np.clip(-desequilibrio(atual, necessidade()), 0, None)
    # quanto cada doadora manda para cada receptora: divide a sobra de cada doadora
    # entre as receptoras, preenchendo as faltas na ordem das regiões
    envio = np.zeros((4, 4))  # envio[i, j] = ônibus de j para i
    falta_restante = falta.astype(float).copy()
    for j in range(4):
        disponivel = float(sobra[j])
        for i in range(4):
            if disponivel <= 0:
                break
            mover = min(disponivel, falta_restante[i])
            envio[i, j] += mover
            falta_restante[i] -= mover
            disponivel -= mover
    M = np.eye(4)
    for j in range(4):
        if atual[j] > 0:
            M[:, j] += envio[:, j] / atual[j]
            M[j, j] -= envio[:, j].sum() / atual[j]
    return M


def aplicar(M, x) -> np.ndarray:
    """T(x) = M x."""
    return M @ np.asarray(x, dtype=float)


def preserva_total(M) -> bool:
    """Etapa 2 (f): a soma de cada coluna é 1  =>  1ᵀ(Mx) = (1ᵀM)x = 1ᵀx."""
    return bool(np.allclose(M.sum(axis=0), 1.0))


def nao_negativa(M) -> bool:
    """Etapa 2 (f): M ≥ 0 e x ≥ 0  =>  Mx ≥ 0 (soma de produtos não negativos)."""
    return bool((M >= -1e-12).all())


def resumo() -> dict:
    """Tudo o que o painel do gestor precisa, em tipos simples (para a API)."""
    atual = distribuicao_atual()
    nec = necessidade()
    M = matriz_redistribuicao(atual)
    nova = np.rint(aplicar(M, atual)).astype(int)
    return {
        "regioes": list(REGIOES),
        "atual": atual.tolist(),
        "necessario": nec.tolist(),
        "proposta": nova.tolist(),
        "total": int(atual.sum()),
        "matriz": np.round(M, 4).tolist(),
        "aviso": "Dados hipotéticos do enunciado. A política é uma proposta da equipe.",
    }


def main():
    info = analisar_sistema()
    print("ETAPA 1 - Diagnóstico")
    print(f"posto(A) = {info['posto_A']}, posto([A|b]) = {info['posto_Ab']}, det(A) = {info['det']:.1f}")
    print(f"Classificação: {info['tipo']} (solução única)" if info["tipo"] == "SPD" else info["tipo"])
    atual = distribuicao_atual()
    for r, v in zip(REGIOES, atual):
        print(f"  {r:<6} {v:>3} ônibus")
    print(f"Satisfaz todos os registros? {'sim' if verificar(atual) else 'não'}\n")

    print("ETAPA 2 - Redistribuição")
    nec = necessidade()
    M = matriz_redistribuicao(atual)
    nova = aplicar(M, atual)
    print(f"{'Região':<7}{'Atual':>6}{'Necessário':>12}{'Proposta':>10}")
    for r, a, n, p in zip(REGIOES, atual, nec, nova):
        print(f"{r:<7}{a:>6}{n:>12}{p:>10.0f}")
    print("\nMatriz da transformação (colunas = origem, linhas = destino):")
    print(np.round(M, 4))
    print(f"Preserva o total? {preserva_total(M)}  |  Nunca gera negativos? {nao_negativa(M)}")


if __name__ == "__main__":
    main()
