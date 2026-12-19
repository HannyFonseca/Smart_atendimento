
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from banco_de_dados.conexao import Base
from banco_de_dados.modelos import Atendimento
import atendimento_humano.contingencia as contingencia


@pytest.fixture
def banco_teste(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    SessaoTeste = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    monkeypatch.setattr(contingencia, "SessionLocal", SessaoTeste)

    banco = SessaoTeste()

    atendimento = Atendimento(
        cliente="Cliente Teste",
        mensagem="Preciso de atendimento humano.",
        departamento="Pendente",
        prioridade="Pendente",
        fila="Atendimento Humano",
        status="Novo"
    )

    banco.add(atendimento)
    banco.commit()
    banco.refresh(atendimento)

    yield banco, atendimento.id

    banco.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_listar_atendimentos_pendentes(banco_teste):
    banco, atendimento_id = banco_teste

    resultado = contingencia.listar_atendimentos_pendentes()

    assert len(resultado) == 1
    assert resultado[0].id == atendimento_id


def test_assumir_atendimento(banco_teste):
    banco, atendimento_id = banco_teste

    resultado = contingencia.assumir_atendimento(atendimento_id)

    assert resultado.status == "Em atendimento"


def test_finalizar_atendimento(banco_teste):
    banco, atendimento_id = banco_teste

    contingencia.assumir_atendimento(atendimento_id)

    resultado = contingencia.finalizar_atendimento(atendimento_id)

    assert resultado.status == "Concluído"


def test_assumir_atendimento_inexistente(banco_teste):
    with pytest.raises(ValueError):
        contingencia.assumir_atendimento(999)


def test_finalizar_atendimento_nao_assumido(banco_teste):
    banco, atendimento_id = banco_teste

    with pytest.raises(ValueError):
        contingencia.finalizar_atendimento(atendimento_id)
