# regras/ — Regras de decisão (Computer Science)

Implementação em Python do circuito "Meu voto é obrigatório?" do trabalho de Computer Science. O trabalho entregue (tabela-verdade, Karnaugh e circuitos no logic.ly) foi feito à mão pelo grupo; aqui as expressões simplificadas viram uma função que o totem e o agente podem chamar.

| Variável | Significado (1 = sim) |
|---|---|
| A | tem 16 anos ou mais |
| B | tem 18 anos ou mais |
| C | tem mais de 70 anos |
| D | é alfabetizado |

- **P = A** (pode votar)
- **O = B · C' · D** (voto obrigatório)
- Combinações impossíveis: A'·B e B'·C. A função recusa essas entradas, que era o ajuste pendente do trabalho ("tratar entradas inválidas").

Fonte: Constituição Federal, art. 14, §1º (consultada em 13/11/2026).

```bash
cd regras
python voto.py                 # pergunta a idade no terminal
python -m pytest tests -q      # equivalência nas 16 linhas + entradas inválidas
```

Uso no código: `situacao_voto(17, alfabetizado=True)` → `{"codigo": "facultativo", "titulo": "Voto facultativo", ...}`.
