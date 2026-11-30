"""
dados_exemplo.py
Registros FICTÍCIOS usados para demonstração e testes.
"""

from servico import Servico


def gerar_servicos_exemplo():
    """Gera os serviços de exemplo um a um (sem usar lista nativa)."""
    yield Servico(105, "Emissão de RG", "Documentos",
                  "Primeira via e segunda via da carteira de identidade.",
                  "Todos os cidadãos", "Poupatempo - agendamento online",
                  "Seg a Sex, 8h às 17h")
    yield Servico(101, "Cadastro Único (CadÚnico)", "Assistência Social",
                  "Inscrição para acesso a programas sociais do governo.",
                  "Famílias de baixa renda", "CRAS do bairro",
                  "Seg a Sex, 8h às 16h")
    yield Servico(110, "Matrícula na rede pública", "Educação",
                  "Matrícula de alunos no ensino fundamental e médio.",
                  "Crianças e adolescentes de 6 a 17 anos",
                  "Secretaria de Educação / site da prefeitura")
    yield Servico(103, "Vacinação de rotina", "Saúde",
                  "Aplicação das vacinas do calendário nacional.",
                  "Todas as idades", "Unidade Básica de Saúde (UBS)",
                  "Seg a Sex, 7h às 19h")
    yield Servico(108, "Mutirão de limpeza do bairro", "Atendimento Comunitário",
                  "Ação voluntária mensal de limpeza de praças e ruas.",
                  "Moradores e voluntários", "Associação de Moradores")
    yield Servico(102, "Carteira de Trabalho Digital", "Documentos",
                  "Orientação para ativar a CTPS digital no celular.",
                  "Trabalhadores", "App Carteira de Trabalho Digital")
    yield Servico(107, "Benefício de Prestação Continuada", "Assistência Social",
                  "Orientação sobre o BPC para idosos e pessoas com deficiência.",
                  "Idosos 65+ e pessoas com deficiência", "INSS - telefone 135")
    yield Servico(104, "Atendimento odontológico", "Saúde",
                  "Consultas e tratamentos dentários básicos.",
                  "Todos os cidadãos", "UBS com equipe de saúde bucal")
