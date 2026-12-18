from fastapi import APIRouter
from pydantic import BaseModel, Field

from banco_de_dados.salvar_atendimento import salvar_atendimento

router = APIRouter()


class MensagemEntrada(BaseModel):
    cliente: str = Field(min_length=1, max_length=100)
    mensagem: str = Field(min_length=1, max_length=5000)


@router.post("/mensagens", status_code=201)
def receber_mensagem(dados: MensagemEntrada):

    atendimento = salvar_atendimento(
        cliente=dados.cliente,
        mensagem=dados.mensagem
    )

    return {
        "status": "Mensagem recebida e salva com sucesso!",
        "id": atendimento.id,
        "cliente": atendimento.cliente,
        "mensagem": atendimento.mensagem,
        "departamento": atendimento.departamento,
        "prioridade": atendimento.prioridade,
        "situacao": atendimento.status
    }