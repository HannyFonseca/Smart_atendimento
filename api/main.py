import logging
import os
import secrets
from banco_de_dados import modelos
from banco_de_dados.conexao import Base, engine
from banco_de_dados.migracoes import (
    migrar_whatsapp_message_id,
    migrar_processamento_status
)

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field, field_validator

from recebimento.receber_mensagem import receber_mensagem
from integracoes.whatsapp.webhook import router as whatsapp_router

load_dotenv()
# Garante que as tabelas existam antes da migração.
Base.metadata.create_all(bind=engine)

# Atualiza o banco sem apagar os atendimentos existentes.
migrar_whatsapp_message_id()
migrar_processamento_status()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


app = FastAPI(
    title="Smart Atendimento",
    description="API de recebimento e direcionamento inteligente de atendimentos",
    version="1.0.0"
)
app.include_router(whatsapp_router)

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


def verificar_chave_api(
    chave_recebida: str | None = Depends(api_key_header)
):
    chave_configurada = os.getenv("SMART_ATENDIMENTO_API_KEY")

    if not chave_configurada:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Autenticação da API não está configurada."
        )

    if not chave_recebida or not secrets.compare_digest(
        chave_recebida.encode("utf-8"),
        chave_configurada.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chave de API ausente ou inválida."
        )


@app.get("/")
def verificar_api():
    return {
        "status": "online",
        "mensagem": "API Smart Atendimento funcionando!"
    }


@app.post("/atendimentos")
def criar_atendimento(
    dados: MensagemRequest,
    _: None = Depends(verificar_chave_api)
):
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