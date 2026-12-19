import recebimento.receber_mensagem as recebimento_module
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from banco_de_dados.conexao import Base
from banco_de_dados.modelos import Atendimento
import banco_de_dados.salvar_atendimento as salvamento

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

def test_processar_mensagem_recebida_do_whatsapp(
    cliente_api, monkeypatch
):
    segredo = "segredo-teste-whatsapp"

    monkeypatch.setenv(
        "WHATSAPP_APP_SECRET",
        segredo
    )

    atendimentos_recebidos = []

    def processar_mensagem_falsa(
        cliente,
        mensagem,
        whatsapp_message_id
    ):
        atendimentos_recebidos.append(
            (cliente, mensagem, whatsapp_message_id)
        )

        return {
            "duplicada": False
        }

    monkeypatch.setattr(
        whatsapp_webhook,
        "processar_mensagem",
        processar_mensagem_falsa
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
    assert resposta.json()["mensagens_duplicadas"] == 0

    assert atendimentos_recebidos == [
        (
            "Maria",
            "Preciso de ajuda com minha conta.",
            "wamid.TESTE123"
        )
    ]
    atendimentos_recebidos = []
def test_nao_criar_atendimento_duplicado_no_banco(
    tmp_path, monkeypatch
):
    caminho = tmp_path / "teste_idempotencia.db"

    engine_teste = create_engine(
        f"sqlite:///{caminho.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    Base.metadata.create_all(bind=engine_teste)

    SessaoTeste = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine_teste
    )

    monkeypatch.setattr(
        salvamento,
        "SessionLocal",
        SessaoTeste
    )

    try:
        primeiro, criado_1 = salvamento.salvar_atendimento_whatsapp(
            cliente="Maria",
            mensagem="Preciso de ajuda.",
            whatsapp_message_id="wamid.TESTE123"
        )

        segundo, criado_2 = salvamento.salvar_atendimento_whatsapp(
            cliente="Maria",
            mensagem="Preciso de ajuda.",
            whatsapp_message_id="wamid.TESTE123"
        )

        assert criado_1 is True
        assert criado_2 is False

        assert primeiro.id == segundo.id

        with SessaoTeste() as banco:
            total = banco.query(Atendimento).count()

        assert total == 1

    finally:
        engine_teste.dispose()    
def test_webhook_ignora_mensagem_duplicada(
    cliente_api, monkeypatch, tmp_path
):
    segredo = "segredo-teste-whatsapp"
    monkeypatch.setenv("WHATSAPP_APP_SECRET", segredo)

    caminho = tmp_path / "webhook_idempotencia.db"

    engine_teste = create_engine(
        f"sqlite:///{caminho.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    Base.metadata.create_all(bind=engine_teste)

    SessaoTeste = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine_teste
    )

    monkeypatch.setattr(
        salvamento,
        "SessionLocal",
        SessaoTeste
    )

    chamadas_ia = []

    def classificar_falsa(mensagem):
        chamadas_ia.append(mensagem)

        return {
            "departamento": "Suporte Técnico",
            "prioridade": "Média",
            "confianca": 0.95
        }

    def direcionar_falso(departamento, prioridade):
        return {
            "departamento": departamento,
            "prioridade": prioridade,
            "fila": departamento,
            "encaminhar_humano": False
        }

    monkeypatch.setattr(
        recebimento_module,
        "classificar_mensagem",
        classificar_falsa
    )

    monkeypatch.setattr(
        recebimento_module,
        "direcionar_atendimento",
        direcionar_falso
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
                                    "profile": {"name": "Maria"},
                                    "wa_id": "5511999999999"
                                }
                            ],
                            "messages": [
                                {
                                    "from": "5511999999999",
                                    "id": "wamid.DUPLICADO123",
                                    "type": "text",
                                    "text": {
                                        "body": "Preciso de ajuda."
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

    headers = {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": assinatura
    }

    try:
        primeira = cliente_api.post(
            "/whatsapp/webhook",
            content=corpo,
            headers=headers
        )

        segunda = cliente_api.post(
            "/whatsapp/webhook",
            content=corpo,
            headers=headers
        )

        assert primeira.status_code == 200
        assert segunda.status_code == 200

        assert primeira.json()["atendimentos_processados"] == 1
        assert segunda.json()["mensagens_duplicadas"] == 1

        assert len(chamadas_ia) == 1

        with SessaoTeste() as banco:
            total = banco.query(Atendimento).count()

            assert total == 1

    finally:
        engine_teste.dispose()
def test_reprocessar_mensagem_apos_falha_da_ia(
    cliente_api, monkeypatch, tmp_path
):
    segredo = "segredo-teste-whatsapp"
    monkeypatch.setenv("WHATSAPP_APP_SECRET", segredo)

    caminho = tmp_path / "teste_reprocessamento.db"

    engine_teste = create_engine(
        f"sqlite:///{caminho.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    Base.metadata.create_all(bind=engine_teste)

    SessaoTeste = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine_teste
    )

    monkeypatch.setattr(
        salvamento,
        "SessionLocal",
        SessaoTeste
    )

    chamadas_ia = []

    def classificar_com_falha(mensagem):
        chamadas_ia.append(mensagem)

        if len(chamadas_ia) == 1:
            raise RuntimeError("Falha simulada da Groq")

        return {
            "departamento": "Suporte Técnico",
            "prioridade": "Média",
            "confianca": 0.95
        }

    def direcionar_falso(departamento, prioridade):
        return {
            "departamento": departamento,
            "prioridade": prioridade,
            "fila": departamento,
            "encaminhar_humano": False
        }

    monkeypatch.setattr(
        recebimento_module,
        "classificar_mensagem",
        classificar_com_falha
    )

    monkeypatch.setattr(
        recebimento_module,
        "direcionar_atendimento",
        direcionar_falso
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
                                    "profile": {"name": "Maria"},
                                    "wa_id": "5511999999999"
                                }
                            ],
                            "messages": [
                                {
                                    "from": "5511999999999",
                                    "id": "wamid.REPROCESSAR123",
                                    "type": "text",
                                    "text": {
                                        "body": "Preciso de ajuda."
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

    headers = {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": assinatura
    }

    try:
        primeira = cliente_api.post(
            "/whatsapp/webhook",
            content=corpo,
            headers=headers
        )

        assert primeira.status_code == 500

        with SessaoTeste() as banco:
            atendimento = banco.query(Atendimento).one()

            assert atendimento.processamento_status == "Erro"
            primeiro_id = atendimento.id

        segunda = cliente_api.post(
            "/whatsapp/webhook",
            content=corpo,
            headers=headers
        )

        assert segunda.status_code == 200
        assert segunda.json()["atendimentos_processados"] == 1
        assert segunda.json()["mensagens_duplicadas"] == 0

        assert len(chamadas_ia) == 2

        with SessaoTeste() as banco:
            atendimentos = banco.query(Atendimento).all()

            assert len(atendimentos) == 1
            assert atendimentos[0].id == primeiro_id
            assert atendimentos[0].processamento_status == "Concluido"

    finally:
        engine_teste.dispose()
    