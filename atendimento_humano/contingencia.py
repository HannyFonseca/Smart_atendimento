
from banco_de_dados.conexao import SessionLocal
from banco_de_dados.modelos import Atendimento, HistoricoAtendimento


def listar_atendimentos_pendentes():
    """
    Lista os atendimentos que aguardam intervenção humana.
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


def assumir_atendimento(
    atendimento_id: int,
    responsavel: str = "Não identificado"
):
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
            raise ValueError(
                "Atendimento não encontrado ou já assumido."
            )

        # Registra a alteração no histórico
        banco.add(
            HistoricoAtendimento(
                atendimento_id=atendimento.id,
                campo="status",
                valor_anterior=atendimento.status,
                valor_novo="Em atendimento",
                responsavel=responsavel
            )
        )

        # Atualiza o status
        atendimento.status = "Em atendimento"

        banco.commit()
        banco.refresh(atendimento)

        return atendimento

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()

def finalizar_atendimento(
    atendimento_id: int,
    responsavel: str = "Não identificado"
):
    """
    Finaliza um chamado que está em atendimento.
    """

    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id,
            Atendimento.fila == "Atendimento Humano",
            Atendimento.status == "Em atendimento"
        ).first()

        if atendimento is None:
            raise ValueError(
                "Atendimento não encontrado ou não está em atendimento."
            )

        # Registra a alteração no histórico
        banco.add(
            HistoricoAtendimento(
                atendimento_id=atendimento.id,
                campo="status",
                valor_anterior=atendimento.status,
                valor_novo="Concluído",
                responsavel="Não identificado"
            )
        )

        # Atualiza o status
        atendimento.status = "Concluído"

        banco.commit()
        banco.refresh(atendimento)

        return atendimento

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()
