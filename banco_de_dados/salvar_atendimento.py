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