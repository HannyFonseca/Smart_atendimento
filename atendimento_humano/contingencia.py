
from banco_de_dados.conexao import SessionLocal
from banco_de_dados.modelos import Atendimento


def listar_atendimentos_pendentes():
    """
    Lista os atendimentos que aguardam intervencao humana.
    """

    banco = SessionLocal()

    try:
        atendimentos = banco.query(Atendimento).filter(
            Atendimento.fila == "Atendimento Humano",
            Atendimento.status == "Novo"
        ).all()

        return atendimentos

    finally:
        banco.close()


def assumir_atendimento(atendimento_id: int):
    """
    Permite que um atendente assuma um chamado pendente.
    """

    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id,
            Atendimento.fila == "Atendimento Humano",
            Atendimento.status == "Novo"
        ).first()

        if atendimento is None:
            raise ValueError("Atendimento nao encontrado ou ja assumido.")

        atendimento.status = "Em atendimento"

        banco.commit()
        banco.refresh(atendimento)

        return atendimento

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()

def finalizar_atendimento(atendimento_id: int):
    """
    Finaliza um chamado que esta em atendimento.
    """

    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id,
            Atendimento.fila == "Atendimento Humano",
            Atendimento.status == "Em atendimento"
        ).first()

        if atendimento is None:
            raise ValueError("Atendimento nao encontrado ou nao esta em atendimento.")

        atendimento.status = "Concluído"

        banco.commit()
        banco.refresh(atendimento)

        return atendimento

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()
