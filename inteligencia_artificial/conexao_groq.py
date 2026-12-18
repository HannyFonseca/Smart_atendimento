import os
from dotenv import load_dotenv
from groq import Groq

# Carrega as variáveis do arquivo .env
load_dotenv()

# Recupera a chave de acesso
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


def conectar_groq():
    if not GROQ_API_KEY:
        raise ValueError("Chave da API Groq não encontrada no arquivo .env")

    cliente = Groq(api_key=GROQ_API_KEY)

    return cliente