from fastapi import FastAPI
from pydantic import BaseModel, Field

from recebimento.receber_mensagem import receber_mensagem


app = FastAPI(
    title="Smart Atendimento",
    description="API de recebimento e direcionamento inteligente de atendimentos",
    version="1.0.0"
)


class MensagemRequest(BaseModel):
    cliente: str = Field(min_length=1)
    mensagem: str = Field(min_length=1)


@app.get("/")
def verificar_api():
    return {
        "status": "online",
        "mensagem": "API Smart Atendimento funcionando!"
    }


@app.post("/atendimentos")
def criar_atendimento(dados: MensagemRequest):
    resultado = receber_mensagem(
        dados.cliente,
        dados.mensagem
    )

    return resultado