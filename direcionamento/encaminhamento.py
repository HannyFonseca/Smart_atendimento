
DEPARTAMENTOS_VALIDOS = {
    "Financeiro",
    "Suporte Técnico",
    "Comercial",
    "Cancelamento",
    "Outros"
}

PRIORIDADES_VALIDAS = ["Alta", "Média", "Baixa"]


def direcionar_atendimento(departamento: str, prioridade: str):
    """
    Identifica o departamento responsável e define a fila.
    Encaminha para atendimento humano quando os dados são inválidos.
    """

    if departamento not in DEPARTAMENTOS_VALIDOS:
        return {
            "departamento": "Pendente",
            "prioridade": "Pendente",
            "fila": "Atendimento Humano",
            "encaminhar_humano": True
        }

    if prioridade not in PRIORIDADES_VALIDAS:
        return {
            "departamento": "Pendente",
            "prioridade": "Pendente",
            "fila": "Atendimento Humano",
            "encaminhar_humano": True
        }

    return {
        "departamento": departamento,
        "prioridade": prioridade,
        "fila": departamento,
        "encaminhar_humano": False
    }
