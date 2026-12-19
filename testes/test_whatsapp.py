import json
import integracoes.whatsapp.webhook as whatsapp_webhook
import pytest
from fastapi.testclient import TestClient

import api.main as api_main
import hashlib
import hmac


@pytest.fixture
def cliente_api():
    return TestClient(api_main.app)


def test_verificar_webhook_com_token_correto(cliente_api, monkeypatch):
    monkeypatch.setenv(
        "WHATSAPP_VERIFY_TOKEN",
        "token-teste-whatsapp"
    )

    resposta = cliente_api.get(
        "/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "token-teste-whatsapp",
            "hub.challenge": "123456"
        }
    )

    assert resposta.status_code == 200
    assert resposta.text == "123456"


def test_rejeitar_webhook_com_token_incorreto(cliente_api, monkeypatch):
    monkeypatch.setenv(
        "WHATSAPP_VERIFY_TOKEN",
        "token-teste-whatsapp"
    )

    resposta = cliente_api.get(
        "/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "token-incorreto",
            "hub.challenge": "123456"
        }
    )

    assert resposta.status_code == 403


def test_rejeitar_webhook_sem_token_configurado(cliente_api, monkeypatch):
    monkeypatch.delenv(
        "WHATSAPP_VERIFY_TOKEN",
        raising=False
    )

    resposta = cliente_api.get(
        "/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "token-teste-whatsapp",
            "hub.challenge": "123456"
        }
    )

    assert resposta.status_code == 503
def gerar_assinatura(corpo: bytes, segredo: str) -> str:
    assinatura = hmac.new(
        segredo.encode("utf-8"),
        corpo,
        hashlib.sha256
    ).hexdigest()

    return f"sha256={assinatura}"


def test_receber_notificacao_com_assinatura_valida(
    cliente_api, monkeypatch
):
    segredo = "segredo-teste-whatsapp"
    monkeypatch.setenv("WHATSAPP_APP_SECRET", segredo)

    corpo = b'{"object":"whatsapp_business_account","entry":[]}'

    assinatura = gerar_assinatura(corpo, segredo)

    resposta = cliente_api.post(
        "/whatsapp/webhook",
        content=corpo,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": assinatura
        }
    )

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "Evento recebido com sucesso!"


def test_rejeitar_notificacao_sem_assinatura(
    cliente_api, monkeypatch
):
    monkeypatch.setenv(
        "WHATSAPP_APP_SECRET",
        "segredo-teste-whatsapp"
    )

    resposta = cliente_api.post(
        "/whatsapp/webhook",
        json={"object": "whatsapp_business_account"}
    )

    assert resposta.status_code == 401


def test_rejeitar_notificacao_com_assinatura_incorreta(
    cliente_api, monkeypatch
):
    monkeypatch.setenv(
        "WHATSAPP_APP_SECRET",
        "segredo-teste-whatsapp"
    )

    resposta = cliente_api.post(
        "/whatsapp/webhook",
        content=b'{"object":"whatsapp_business_account"}',
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": "sha256=" + "0" * 64
        }
    )

    assert resposta.status_code == 401


def test_rejeitar_notificacao_sem_segredo_configurado(
    cliente_api, monkeypatch
):
    monkeypatch.delenv(
        "WHATSAPP_APP_SECRET",
        raising=False
    )

    resposta = cliente_api.post(
        "/whatsapp/webhook",
        json={"object": "whatsapp_business_account"}
    )

    assert resposta.status_code == 503


def test_rejeitar_json_invalido(
    cliente_api, monkeypatch
):
    segredo = "segredo-teste-whatsapp"
    monkeypatch.setenv("WHATSAPP_APP_SECRET", segredo)

    corpo = b'{"object":'

    assinatura = gerar_assinatura(corpo, segredo)

    resposta = cliente_api.post(
        "/whatsapp/webhook",
        content=corpo,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": assinatura
        }
    )

    assert resposta.status_code == 400
def test_processar_mensagem_recebida_do_whatsapp(
    cliente_api, monkeypatch
):
    segredo = "segredo-teste-whatsapp"

    monkeypatch.setenv(
        "WHATSAPP_APP_SECRET",
        segredo
    )

    atendimentos_recebidos = []

    def receber_mensagem_falsa(cliente, mensagem):
        atendimentos_recebidos.append((cliente, mensagem))

    monkeypatch.setattr(
        whatsapp_webhook,
        "receber_mensagem",
        receber_mensagem_falsa
    )

    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "contacts": [
                                {
                                    "profile": {
                                        "name": "Maria"
                                    },
                                    "wa_id": "5511999999999"
                                }
                            ],
                            "messages": [
                                {
                                    "from": "5511999999999",
                                    "id": "wamid.TESTE123",
                                    "type": "text",
                                    "text": {
                                        "body": "Preciso de ajuda com minha conta."
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    corpo = json.dumps(payload).encode("utf-8")

    assinatura = gerar_assinatura(corpo, segredo)

    resposta = cliente_api.post(
        "/whatsapp/webhook",
        content=corpo,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": assinatura
        }
    )

    assert resposta.status_code == 200

    assert resposta.json()["atendimentos_processados"] == 1

    assert atendimentos_recebidos == [
        ("Maria", "Preciso de ajuda com minha conta.")
    ]