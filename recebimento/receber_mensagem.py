from fastapi import APIRouter
from pydantic import BaseModel, Field
from banco_de_dados.salvar_atendimento import (
    salvar_atendimento,
    salvar_atendimento_whatsapp,
    atualizar_classificacao,
    atualizar_processamento_status
)

from inteligencia_artificial.classificador import classificar_mensagem
from direcionamento.encaminhamento import direcionar_atendimento


router = APIRouter()


class MensagemEntrada(BaseModel):
    cliente: str = Field(min_length=1, max_length=100)
    mensagem: str = Field(min_length=1, max_length=5000)


def processar_mensagem(
    cliente: str,
    mensagem: str,
    whatsapp_message_id: str | None = None
):
    if whatsapp_message_id:
        atendimento, deve_processar = salvar_atendimento_whatsapp(
            cliente=cliente,
            mensagem=mensagem,
            whatsapp_message_id=whatsapp_message_id
        )

        if not deve_processar:
            return {
                "status": "Mensagem ja processada ou em processamento.",
                "id": atendimento.id,
                "duplicada": True
            }

    else:
        atendimento = salvar_atendimento(
            cliente=cliente,
            mensagem=mensagem
        )

        atualizar_processamento_status(
            atendimento.id,
            "Processando"
        )

    try:
        # Classificação pela inteligência artificial.
        classificacao = classificar_mensagem(mensagem)

        # Direcionamento do atendimento.
        direcionamento = direcionar_atendimento(
            departamento=classificacao["departamento"],
            prioridade=classificacao["prioridade"]
        )

        # Atualização dos dados do atendimento.
        atendimento = atualizar_classificacao(
            atendimento_id=atendimento.id,
            departamento=direcionamento["departamento"],
            prioridade=direcionamento["prioridade"],
            fila=direcionamento["fila"]
        )

        # Confirma que o processamento terminou.
        atualizar_processamento_status(
            atendimento.id,
            "Concluido"
        )

        return {
            "status": "Mensagem recebida e processada!",
            "id": atendimento.id,
            "cliente": atendimento.cliente,
            "mensagem": atendimento.mensagem,
            "departamento": atendimento.departamento,
            "prioridade": atendimento.prioridade,
            "fila": atendimento.fila,
            "situacao": atendimento.status,
            "confianca": classificacao["confianca"],
            "encaminhar_humano": direcionamento["encaminhar_humano"]
        }

    except Exception:
        # Registra a falha para permitir uma nova tentativa.
        atualizar_processamento_status(
            atendimento.id,
            "Erro"
        )

        raise
def receber_mensagem(cliente: str, mensagem: str):
    return processar_mensagem(
        cliente=cliente,
        mensagem=mensagem
    )
