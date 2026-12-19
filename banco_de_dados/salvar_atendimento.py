from sqlalchemy.exc import IntegrityError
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
def salvar_atendimento_whatsapp(
    cliente: str,
    mensagem: str,
    whatsapp_message_id: str
):
    if not whatsapp_message_id or not whatsapp_message_id.strip():
        raise ValueError("ID da mensagem do WhatsApp é obrigatório.")

    banco = SessionLocal()

    try:
        novo_atendimento = Atendimento(
            cliente=cliente,
            mensagem=mensagem,
            whatsapp_message_id=whatsapp_message_id,
            processamento_status="Pendente"
        )

        banco.add(novo_atendimento)

        try:
            banco.commit()
            banco.refresh(novo_atendimento)
            atendimento_id = novo_atendimento.id

        except IntegrityError:
            banco.rollback()

            existente = banco.query(Atendimento).filter(
                Atendimento.whatsapp_message_id == whatsapp_message_id
            ).first()

            if existente is None:
                raise

            atendimento_id = existente.id

        # Permite processar mensagens novas ou que apresentaram erro.
        resultado = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id,
            Atendimento.processamento_status.in_([
                "Pendente",
                "Erro"
            ])
        ).update(
            {
                "processamento_status": "Processando"
            },
            synchronize_session=False
        )

        banco.commit()

        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id
        ).first()

        if atendimento is None:
            raise ValueError("Atendimento não encontrado.")

        deve_processar = resultado == 1

        return atendimento, deve_processar

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()
def atualizar_processamento_status(
    atendimento_id: int,
    novo_status: str
):
    status_permitidos = {
        "Pendente",
        "Processando",
        "Erro",
        "Concluido"
    }

    if novo_status not in status_permitidos:
        raise ValueError("Status de processamento inválido.")

    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id
        ).first()

        if atendimento is None:
            raise ValueError("Atendimento não encontrado.")

        atendimento.processamento_status = novo_status

        banco.commit()
        banco.refresh(atendimento)

        return atendimento

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()