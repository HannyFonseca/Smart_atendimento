import hashlib
import hmac
import json
import logging
import os
import secrets

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from starlette.concurrency import run_in_threadpool

from recebimento.receber_mensagem import processar_mensagem


load_dotenv()

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/whatsapp",
    tags=["WhatsApp"]
)

def extrair_mensagens_texto(payload: dict) -> list[tuple[str, str, str]]:
    mensagens_extraidas = []

    if payload.get("object") != "whatsapp_business_account":
        return mensagens_extraidas

    for entrada in payload.get("entry", []):
        if not isinstance(entrada, dict):
            continue

        for mudanca in entrada.get("changes", []):
            if not isinstance(mudanca, dict):
                continue

            if mudanca.get("field") != "messages":
                continue

            valor = mudanca.get("value", {})

            if not isinstance(valor, dict):
                continue

            contatos = valor.get("contacts", [])
            mensagens = valor.get("messages", [])

            if not isinstance(contatos, list):
                contatos = []

            if not isinstance(mensagens, list):
                continue

            for mensagem in mensagens:
                if not isinstance(mensagem, dict):
                    continue

                if mensagem.get("type") != "text":
                    continue

                remetente = mensagem.get("from")
                identificador = mensagem.get("id")
                texto = mensagem.get("text", {})

                if not isinstance(remetente, str) or not remetente:
                    continue

                if not isinstance(identificador, str) or not identificador:
                    continue

                if not isinstance(texto, dict):
                    continue

                conteudo = texto.get("body")

                if not isinstance(conteudo, str) or not conteudo.strip():
                    continue

                nome_cliente = None

                for contato in contatos:
                    if not isinstance(contato, dict):
                        continue

                    if contato.get("wa_id") == remetente:
                        perfil = contato.get("profile", {})

                        if isinstance(perfil, dict):
                            nome_cliente = perfil.get("name")

                        break

                if not isinstance(nome_cliente, str) or not nome_cliente.strip():
                    nome_cliente = remetente

                mensagens_extraidas.append(
                    (
                        nome_cliente.strip(),
                        conteudo.strip(),
                        identificador
                    )
                )

    return mensagens_extraidas

@router.get("/webhook", response_class=PlainTextResponse)
def verificar_webhook(request: Request):

    token_configurado = os.getenv("WHATSAPP_VERIFY_TOKEN")

    if not token_configurado:
        raise HTTPException(
            status_code=503,
            detail="Token de verificacao nao configurado."
        )

    modo = request.query_params.get("hub.mode")
    token_recebido = request.query_params.get("hub.verify_token")
    desafio = request.query_params.get("hub.challenge")

    if (
        modo == "subscribe"
        and token_recebido
        and secrets.compare_digest(
            token_recebido,
            token_configurado
        )
        and desafio
    ):
        return PlainTextResponse(content=desafio)

    raise HTTPException(
        status_code=403,
        detail="Falha na verificacao do webhook."
    )


@router.post("/webhook")
async def receber_notificacao(request: Request):

    segredo_app = os.getenv("WHATSAPP_APP_SECRET")

    if not segredo_app:
        raise HTTPException(
            status_code=503,
            detail="Segredo do aplicativo nao configurado."
        )

    assinatura_recebida = request.headers.get(
        "X-Hub-Signature-256"
    )

    if not assinatura_recebida:
        raise HTTPException(
            status_code=401,
            detail="Assinatura ausente."
        )

    corpo = await request.body()

    assinatura_esperada = "sha256=" + hmac.new(
        segredo_app.encode("utf-8"),
        corpo,
        hashlib.sha256
    ).hexdigest()

    if not secrets.compare_digest(
        assinatura_recebida,
        assinatura_esperada
    ):
        raise HTTPException(
            status_code=401,
            detail="Assinatura invalida."
        )

    try:
        payload = json.loads(corpo)

    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Conteudo JSON invalido."
        )

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=400,
            detail="Estrutura JSON invalida."
        )

    mensagens = extrair_mensagens_texto(payload)

    processadas = 0
    duplicadas = 0

    try:
        for cliente, texto, identificador in mensagens:

            resultado = await run_in_threadpool(
                processar_mensagem,
                cliente,
                texto,
                identificador
            )

            if resultado.get("duplicada"):
                duplicadas += 1
            else:
                processadas += 1

    except Exception:
        logger.exception(
            "Erro ao processar mensagem recebida pelo WhatsApp."
        )

        raise HTTPException(
            status_code=500,
            detail="Nao foi possivel processar a mensagem."
        ) from None

    return {
        "status": "Evento recebido com sucesso!",
        "atendimentos_processados": processadas,
        "mensagens_duplicadas": duplicadas
    }
