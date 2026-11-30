"""
modulos.py - liga a API às pastas dos trabalhos.

Cada trabalho continua na sua pasta, rodando sozinho. Aqui só colocamos essas pastas
no caminho de importação do Python, para a API chamar as funções delas sem copiar código.
Os nomes de arquivo que a API importa não se repetem entre as pastas (o único repetido
é main.py, que a API nunca importa).
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTAS = ["agente", "busca", "cadastro", "energia", "frota", "indicadores", "iot", "regras"]

for pasta in PASTAS:
    caminho = str(RAIZ / pasta)
    if caminho not in sys.path:
        sys.path.append(caminho)  # append: as pastas da própria API têm prioridade
