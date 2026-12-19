from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime, timezone

from banco_de_dados.conexao import Base


class Atendimento(Base):
    __tablename__ = "atendimentos"

    id = Column(Integer, primary_key=True, index=True)
    cliente = Column(String(100), nullable=False)
    mensagem = Column(Text, nullable=False)
    departamento = Column(String(100), default="Pendente")
    fila = Column(String(100), default="Atendimento Humano")
    prioridade = Column(String(20), default="Pendente")
    status = Column(String(30), default="Novo")
    data_criacao = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )