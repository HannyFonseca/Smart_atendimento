
from fastapi import APIRouter
from pydantic import BaseModel, Field

from banco_de_dados.salvar_atendimento import (
    salvar_atendimento,
    atualizar_classificacao
)
from inteligencia_artificial.classificador import classificar_mensagem

router = APIRouter()


class MensagemEntrada(BaseModel):
    cliente: str = Field(min_length=1, max_length=100)
    mensagem: str = Field(min_length=1, max_length=5000)


@router.post("/mensagens", status_code=201)
def receber_mensagem(dados: MensagemEntrada):

    # Primeiro, salva a mensagem no banco.
    atendimento = salvar_atendimento(
        cliente=dados.cliente,
        mensagem=dados.mensagem
    )

    # Depois, solicita a classificação à IA.
    classificacao = classificar_mensagem(dados.mensagem)

    # Atualiza o banco somente se a classificação for válida.
    if not classificacao["encaminhar_humano"]:
        atendimento = atualizar_classificacao(
            atendimento_id=atendimento.id,
            departamento=classificacao["departamento"],
            prioridade=classificacao["prioridade"]
        )

    return {
        "status": "Mensagem recebida e processada!",
        "id": atendimento.id,
        "cliente": atendimento.cliente,
        "mensagem": atendimento.mensagem,
        "departamento": atendimento.departamento,
        "prioridade": atendimento.prioridade,
        "situacao": atendimento.status,
        "confianca": classificacao["confianca"],
        "encaminhar_humano": classificacao["encaminhar_humano"]
    }
