from sqlalchemy import Column, Integer, String, Text, DateTime, Index
from datetime import datetime, timezone

from banco_de_dados.conexao import Base


class Atendimento(Base):
    __tablename__ = "atendimentos"

    id = Column(Integer, primary_key=True, index=True)
    cliente = Column(String(100), nullable=False)
    mensagem = Column(Text, nullable=False)

    whatsapp_message_id = Column(String(255), nullable=True)

    processamento_status = Column(
        String(20),
        nullable=False,
        default="Pendente"
    )

    departamento = Column(String(100), default="Pendente")
    fila = Column(String(100), default="Atendimento Humano")
    prioridade = Column(String(20), default="Pendente")
    status = Column(String(30), default="Novo")

    data_criacao = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        Index(
            "uq_atendimentos_whatsapp_message_id",
            "whatsapp_message_id",
            unique=True
        ),
    )