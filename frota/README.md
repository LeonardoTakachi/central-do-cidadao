# frota/ — Frota de ônibus (Modelagem Matemática e Computacional)

Mobilidade urbana com Álgebra Linear, sobre os dados hipotéticos do enunciado.

**Etapa 1 — situação atual.** Os registros do Relatório I formam o sistema `A·x = b`, com `x = [N, S, L, O]`:

| Equação | Registro |
|---|---|
| N + S + L + O = 72 | frota total |
| N + 2S + O = 76 | Norte + Oeste + dobro do Sul |
| S + 2L = 52 | Sul + dobro do Leste |
| N + L + 2O = 76 | Norte + Leste + dobro do Oeste |

posto(A) = posto([A|b]) = 4 = número de incógnitas e det(A) = 3 ≠ 0, então o sistema é possível e determinado (Rouché-Capelli): **N = 12, S = 20, L = 16, O = 24**.

**Etapa 2 — redistribuição.** Necessidade = passageiros ÷ 40 = **14, 19, 18, 21** (soma 72). A política proposta: regiões com sobra cedem ônibus às regiões com falta, na proporção da própria frota. Ela vira a transformação linear `T(x) = M·x`:

```
        N     S      L     O      (origem)
N  [ 1.00  0.05   0.00  0.0417 ]
S  [ 0.00  0.95   0.00  0.0000 ]
L  [ 0.00  0.00   1.00  0.0833 ]
O  [ 0.00  0.00   0.00  0.8750 ]
```

- Cada coluna soma 1, então o total se preserva: 1ᵀ(Mx) = (1ᵀM)x = 1ᵀx.
- Todos os coeficientes são ≥ 0, então uma frota não negativa nunca vira negativa.

```bash
cd frota
python frota.py                # etapas 1 e 2 no terminal
python -m pytest tests -q
```

> Esta pasta foi gerada na integração (a entrega original não estava disponível) e segue o enunciado da GS.
