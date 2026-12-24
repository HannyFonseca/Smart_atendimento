from sqlalchemy import Column, Integer, String, Text, DateTime, Index, ForeignKey, Boolean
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

class HistoricoAtendimento(Base):
    """
    Registra as alterações realizadas nos atendimentos.
    """

    __tablename__ = "historico_atendimentos"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    atendimento_id = Column(
        Integer,
        ForeignKey("atendimentos.id"),
        nullable=False,
        index=True
    )

    campo = Column(
        String(50),
        nullable=False
    )

    valor_anterior = Column(
        Text,
        nullable=True
    )

    valor_novo = Column(
        Text,
        nullable=True
    )

    responsavel = Column(
        String(100),
        nullable=False,
        default="Não identificado"
    )

    data_alteracao = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

class Operador(Base):
    """
    Armazena os usuários autorizados a acessar o Smart Atendimento.
    """

    __tablename__ = "operadores"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    nome = Column(
        String(100),
        nullable=False
    )

    email = Column(
        String(255),
        nullable=False,
        unique=True,
        index=True
    )

    senha_hash = Column(
        String(255),
        nullable=False
    )

    perfil = Column(
        String(20),
        nullable=False,
        default="atendente"
    )

    ativo = Column(
        Boolean,
        nullable=False,
        default=True
    )

    data_criacao = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
