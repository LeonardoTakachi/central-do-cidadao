"""
rodar_testes.py - roda os testes de todas as pastas, cada uma no seu diretório.

Cada módulo veio de um trabalho diferente e tem nomes de arquivo iguais (main.py,
normalizar...), então os testes rodam pasta por pasta, não todos juntos.
Uso:  python rodar_testes.py
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PASTAS = {"api": "tests", "agente": "tests", "busca": "tests", "cadastro": "tests", "energia": "testes",
          "frota": "tests", "indicadores": "tests", "iot": "tests", "regras": "tests", "web": "tests"}


def main():
    falhas = []
    for pasta, testes in PASTAS.items():
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", testes],
                           cwd=RAIZ / pasta, capture_output=True, text=True)
        resumo = (r.stdout.strip().splitlines() or ["(sem saída)"])[-1]
        print(f"{'OK ' if r.returncode == 0 else 'ERRO'}  {pasta:<12} {resumo}")
        if r.returncode != 0:
            falhas.append(pasta)
            print(r.stdout[-2000:], r.stderr[-2000:])
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
