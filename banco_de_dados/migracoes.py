from sqlalchemy import inspect, text

from banco_de_dados.conexao import engine


def migrar_whatsapp_message_id():
    """
    Adiciona o identificador do WhatsApp ao banco
    sem apagar os atendimentos existentes.
    """

    with engine.begin() as conexao:

        inspetor = inspect(conexao)

        if not inspetor.has_table("atendimentos"):
            raise RuntimeError(
                "A tabela atendimentos ainda nao existe."
            )

        colunas = {
            coluna["name"]
            for coluna in inspetor.get_columns("atendimentos")
        }

        if "whatsapp_message_id" not in colunas:
            conexao.execute(
                text("""
                    ALTER TABLE atendimentos
                    ADD COLUMN whatsapp_message_id VARCHAR(255)
                """)
            )

        conexao.execute(
            text("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                uq_atendimentos_whatsapp_message_id
                ON atendimentos (whatsapp_message_id)
            """)
        )