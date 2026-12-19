import logging

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from recebimento.receber_mensagem import receber_mensagem


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="Smart Atendimento",
    description="API de recebimento e direcionamento inteligente de atendimentos",
    version="1.0.0"
)


class MensagemRequest(BaseModel):
    cliente: str = Field(min_length=1, max_length=100)
    mensagem: str = Field(min_length=1, max_length=5000)

    @field_validator("cliente", "mensagem")
    @classmethod
    def validar_texto(cls, valor: str) -> str:
        valor = valor.strip()

        if not valor:
            raise ValueError("O campo não pode estar vazio.")

        return valor


@app.get("/")
def verificar_api():
    return {
        "status": "online",
        "mensagem": "API Smart Atendimento funcionando!"
    }


@app.post("/atendimentos")
def criar_atendimento(dados: MensagemRequest):

    try:
        resultado = receber_mensagem(
            dados.cliente,
            dados.mensagem
        )

        return resultado

    except Exception:
        logger.exception("Erro inesperado ao processar atendimento.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível processar o atendimento. Tente novamente mais tarde."
        ) from None