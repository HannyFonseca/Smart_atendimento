
from direcionamento.encaminhamento import direcionar_atendimento


def test_direcionar_financeiro():
    resultado = direcionar_atendimento("Financeiro", "Alta")

    assert resultado["departamento"] == "Financeiro"
    assert resultado["fila"] == "Financeiro"
    assert resultado["prioridade"] == "Alta"
    assert resultado["encaminhar_humano"] is False


def test_direcionar_suporte_tecnico():
    resultado = direcionar_atendimento("Suporte Técnico", "Média")

    assert resultado["departamento"] == "Suporte Técnico"
    assert resultado["fila"] == "Suporte Técnico"
    assert resultado["prioridade"] == "Média"


def test_departamento_invalido():
    resultado = direcionar_atendimento("Departamento inválido", "Alta")

    assert resultado["departamento"] == "Pendente"
    assert resultado["fila"] == "Atendimento Humano"
    assert resultado["encaminhar_humano"] is True


def test_prioridade_invalida():
    resultado = direcionar_atendimento("Comercial", "Urgente")

    assert resultado["departamento"] == "Pendente"
    assert resultado["fila"] == "Atendimento Humano"
    assert resultado["encaminhar_humano"] is True
