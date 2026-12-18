from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Local onde o banco de dados será armazenado
DATABASE_URL = "sqlite:///./atendimentos.db"

# Criação da conexão
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Criação das sessões
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base para criação dos modelos
Base = declarative_base()