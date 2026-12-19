from fastapi import APIRouter
from pydantic import BaseModel, Field

from banco_de_dados.salvar_atendimento import (
    salvar_atendimento,
    salvar_atendimento_whatsapp,
    atualizar_classificacao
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
        atendimento, criado = salvar_atendimento_whatsapp(
            cliente=cliente,
            mensagem=mensagem,
            whatsapp_message_id=whatsapp_message_id
        )
    else:
        atendimento = salvar_atendimento(
            cliente=cliente,
            mensagem=mensagem
        )
        criado = True

    # Se a mensagem já existir, não chama a IA novamente.
    if not criado:
        return {
            "status": "Mensagem duplicada ignorada!",
            "id": atendimento.id,
            "duplicada": True
        }

    # Classifica a mensagem com inteligência artificial.
    classificacao = classificar_mensagem(mensagem)

    # Define o departamento e a fila de destino.
    direcionamento = direcionar_atendimento(
        departamento=classificacao["departamento"],
        prioridade=classificacao["prioridade"]
    )

    # Atualiza a classificação no banco.
    atendimento = atualizar_classificacao(
        atendimento_id=atendimento.id,
        departamento=direcionamento["departamento"],
        prioridade=direcionamento["prioridade"],
        fila=direcionamento["fila"]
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


def receber_mensagem(cliente: str, mensagem: str):
    return processar_mensagem(
        cliente=cliente,
        mensagem=mensagem
    )
def receber_mensagem(cliente: str, mensagem: str):
    return processar_mensagem(
        cliente=cliente,
        mensagem=mensagem
    )


def receber_mensagem(cliente: str, mensagem: str):
    return processar_mensagem(
        cliente=cliente,
        mensagem=mensagem
    )

@router.post("/mensagens", status_code=201)
def receber_mensagem_endpoint(dados: MensagemEntrada):

    return processar_mensagem(
        cliente=dados.cliente,
        mensagem=dados.mensagem
    )