
from fastapi import FastAPI
from recebimento.receber_mensagem import router
from banco_de_dados.conexao import Base, engine
from banco_de_dados import modelos

Base.metadata.create_all(bind=engine)

# Criando a aplicação
app = FastAPI(
    title="Smart Atendimento",
    description="Sistema inteligente de atendimento ao cliente",
    version="1.0.0"
)

# Conectando o módulo de recebimento
app.include_router(
    router,
    prefix="/api",
    tags=["Recebimento"]
)


@app.get("/")
def inicio():
    return {
        "mensagem": "Smart Atendimento funcionando!"
    }
