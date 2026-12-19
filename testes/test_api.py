import pytest
from fastapi.testclient import TestClient

import api.main as api_main


@pytest.fixture
def cliente_api():
    return TestClient(api_main.app)


def test_verificar_api(cliente_api):
    resposta = cliente_api.get("/")

    assert resposta.status_code == 200
    assert resposta.json() == {
    "status": "online",
    "mensagem": "API Smart Atendimento funcionando!"
}

def test_criar_atendimento(cliente_api, monkeypatch):

    resultado_esperado = {
        "status": "Mensagem recebida e processada!",
        "id": 123,
        "cliente": "Maria",
        "mensagem": "Preciso de ajuda com minha conta.",
        "departamento": "Suporte Técnico",
        "prioridade": "Média",
        "fila": "Suporte Técnico",
        "situacao": "Novo",
        "confianca": 0.95,
        "encaminhar_humano": False
    }

    def receber_mensagem_falsa(cliente, mensagem):
        return resultado_esperado

    monkeypatch.setattr(
        api_main,
        "receber_mensagem",
        receber_mensagem_falsa
    )

    resposta = cliente_api.post(
        "/atendimentos",
        json={
            "cliente": "Maria",
            "mensagem": "Preciso de ajuda com minha conta."
        }
    )

    assert resposta.status_code == 200
    assert resposta.json() == resultado_esperado


def test_criar_atendimento_sem_cliente(cliente_api):
    resposta = cliente_api.post(
        "/atendimentos",
        json={
            "mensagem": "Preciso de ajuda."
        }
    )

    assert resposta.status_code == 422