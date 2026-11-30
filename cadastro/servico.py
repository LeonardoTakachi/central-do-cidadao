"""
servico.py
Modelo de dados de um serviço/orientação ao cidadão (Citizen Assist AI).
"""

# Categorias aceitas pelo sistema. Restringir a uma lista fixa evita
# cadastros inconsistentes (ex.: "Saude", "saúde", "SAUDE").
CATEGORIAS = (
    "Documentos",
    "Assistência Social",
    "Educação",
    "Saúde",
    "Atendimento Comunitário",
    "Outros",
)


class Servico:
    """Representa um registro de serviço ou orientação ao cidadão."""

    def __init__(self, id_servico, titulo, categoria, descricao,
                 publico_alvo, canal, horario=""):
        self.id = id_servico            # identificador único (int > 0)
        self.titulo = titulo            # nome do serviço
        self.categoria = categoria      # uma das CATEGORIAS
        self.descricao = descricao      # o que é / como funciona
        self.publico_alvo = publico_alvo  # quem pode usar
        self.canal = canal              # canal ou local de atendimento
        self.horario = horario          # campo extra (opcional)

    def __str__(self):
        texto = (f"  ID ............: {self.id}\n"
                 f"  Título ........: {self.titulo}\n"
                 f"  Categoria .....: {self.categoria}\n"
                 f"  Descrição .....: {self.descricao}\n"
                 f"  Público-alvo ..: {self.publico_alvo}\n"
                 f"  Canal/Local ...: {self.canal}")
        if self.horario:
            texto += f"\n  Horário .......: {self.horario}"
        return texto

    def resumo(self):
        """Linha curta usada na listagem em tabela."""
        return f"{self.id:>4} | {self.titulo[:38]:<38} | {self.categoria}"
