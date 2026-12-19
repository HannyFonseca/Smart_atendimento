from banco_de_dados.conexao import SessionLocal
from banco_de_dados.modelos import Atendimento


def salvar_atendimento(cliente: str, mensagem: str):
    banco = SessionLocal()

    try:
        novo_atendimento = Atendimento(
            cliente=cliente,
            mensagem=mensagem
        )

        banco.add(novo_atendimento)
        banco.commit()
        banco.refresh(novo_atendimento)

        return novo_atendimento

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()

def atualizar_classificacao(
    atendimento_id: int,
    departamento: str,
    prioridade: str,
    fila: str
):
    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id
        ).first()

        if atendimento is None:
            raise ValueError("Atendimento não encontrado.")

        atendimento.departamento = departamento
        atendimento.prioridade = prioridade
        atendimento.fila = fila

        banco.commit()
        banco.refresh(atendimento)

        return atendimento

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()