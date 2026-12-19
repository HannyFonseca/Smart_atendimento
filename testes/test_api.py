import pytest
from fastapi.testclient import TestClient

import api.main as api_main


@pytest.fixture
def cliente_api(monkeypatch):
    monkeypatch.setenv(
        "SMART_ATENDIMENTO_API_KEY",
        "chave-teste-segura"
    )

    return TestClient(
        api_main.app,
        headers={"X-API-Key": "chave-teste-segura"}
    )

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
    
@pytest.mark.parametrize("campo", ["cliente", "mensagem"])
def test_rejeitar_campos_com_apenas_espacos(cliente_api, campo):
    dados = {
        "cliente": "Maria",
        "mensagem": "Preciso de ajuda."
    }

    dados[campo] = "   "

    resposta = cliente_api.post(
        "/atendimentos",
        json=dados
    )

    assert resposta.status_code == 422


def test_rejeitar_cliente_muito_longo(cliente_api):
    resposta = cliente_api.post(
        "/atendimentos",
        json={
            "cliente": "A" * 101,
            "mensagem": "Preciso de ajuda."
        }
    )

    assert resposta.status_code == 422


def test_rejeitar_mensagem_muito_longa(cliente_api):
    resposta = cliente_api.post(
        "/atendimentos",
        json={
            "cliente": "Maria",
            "mensagem": "A" * 5001
        }
    )

    assert resposta.status_code == 422


def test_tratar_erro_no_processamento(cliente_api, monkeypatch):

    def gerar_erro(cliente, mensagem):
        raise RuntimeError("Erro simulado")

    monkeypatch.setattr(
        api_main,
        "receber_mensagem",
        gerar_erro
    )

    resposta = cliente_api.post(
        "/atendimentos",
        json={
            "cliente": "Maria",
            "mensagem": "Preciso de ajuda."
        }
    )

    assert resposta.status_code == 500
    assert resposta.json() == {
        "detail": "Não foi possível processar o atendimento. Tente novamente mais tarde."
    }
def test_rejeitar_requisicao_sem_chave_api(cliente_api):
    cliente_sem_chave = TestClient(api_main.app)

    resposta = cliente_sem_chave.post(
        "/atendimentos",
        json={
            "cliente": "Maria",
            "mensagem": "Preciso de ajuda."
        }
    )

    assert resposta.status_code == 401


def test_rejeitar_chave_api_incorreta(cliente_api):
    resposta = cliente_api.post(
        "/atendimentos",
        headers={"X-API-Key": "chave-incorreta"},
        json={
            "cliente": "Maria",
            "mensagem": "Preciso de ajuda."
        }
    )

    assert resposta.status_code == 401