# logica.py - regras do monitor de vagas, sem acesso ao hardware.
# Roda tanto no MicroPython (Pico) quanto no Python do computador (testes).

LIMITE_CM = 50          # abaixo disso a vaga está ocupada
LEITURAS_MEDIA = 3      # média de 3 leituras por vaga
INDICE_PCD = 2          # a vaga 3 (índice 2) é a vaga PCD
CANCELA_ABERTA = 90     # graus do servo
CANCELA_FECHADA = 0


def media(valores):
    """Média das leituras válidas (ignora None = sensor sem eco)."""
    validos = [v for v in valores if v is not None]
    if not validos:
        return None
    return sum(validos) / len(validos)


def vaga_ocupada(distancia_cm):
    """Sem leitura, considera livre (falha do sensor não pode fechar a cancela)."""
    if distancia_cm is None:
        return False
    return distancia_cm < LIMITE_CM


def contar_livres(ocupadas):
    return sum(1 for o in ocupadas if not o)


def angulo_cancela(livres):
    return CANCELA_FECHADA if livres == 0 else CANCELA_ABERTA


def textos_display(livres):
    """Duas linhas de 16 caracteres para o LCD."""
    if livres == 0:
        linha1 = "LOTADO!"
        linha2 = "Cancela fechada"
    else:
        linha1 = "Vagas livres: " + str(livres)
        linha2 = "Cancela aberta"
    return linha1[:16], linha2[:16]


def alerta_pcd(estado_anterior, estado_atual):
    """Bipa quando a vaga PCD passa de livre para ocupada."""
    return (not estado_anterior[INDICE_PCD]) and estado_atual[INDICE_PCD]


def status_json(ocupadas):
    """Linha enviada pela Serial (e depois para a API /vagas na Fase 4)."""
    livres = contar_livres(ocupadas)
    vagas = ",".join("0" if o else "1" for o in ocupadas)  # 1 = livre
    pcd = "true" if not ocupadas[INDICE_PCD] else "false"
    cancela = "aberta" if livres else "fechada"
    return ('STATUS {"vagas":[' + vagas + '],"livres":' + str(livres) +
            ',"pcd_livre":' + pcd + ',"cancela":"' + cancela + '"}')
