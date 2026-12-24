
import re
from getpass import getpass

from sqlalchemy.exc import IntegrityError

from banco_de_dados.conexao import SessionLocal
from banco_de_dados.modelos import Operador
from seguranca.senhas import gerar_hash_senha


def criar_administrador():
    banco = SessionLocal()

    try:
        # Verifica se já existe um administrador
        administrador = banco.query(Operador).filter(
            Operador.perfil == "administrador"
        ).first()

        if administrador:
            print("Já existe um administrador cadastrado.")
            return

        print("\n=== CADASTRO DO ADMINISTRADOR ===\n")

        nome = input("Nome completo: ").strip()
        email = input("E-mail: ").strip().lower()

        # Validação do nome
        if not nome or len(nome) > 100:
            print("Nome inválido.")
            return

        # Validação do e-mail
        if (
            len(email) > 255
            or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        ):
            print("E-mail inválido.")
            return

        # Verifica se o e-mail já existe
        operador_existente = banco.query(Operador).filter(
            Operador.email == email
        ).first()

        if operador_existente:
            print("Este e-mail já está cadastrado.")
            return

        # Solicita senha sem exibi-la no terminal
        senha = getpass("Senha (mínimo 12 caracteres): ")
        confirmar_senha = getpass("Confirme a senha: ")

        if len(senha) < 12:
            print("A senha precisa ter pelo menos 12 caracteres.")
            return

        if senha != confirmar_senha:
            print("As senhas não correspondem.")
            return

        # Cria o administrador
        novo_administrador = Operador(
            nome=nome,
            email=email,
            senha_hash=gerar_hash_senha(senha),
            perfil="administrador",
            ativo=True
        )

        banco.add(novo_administrador)
        banco.commit()

        print("\nAdministrador cadastrado com sucesso!")
        print("ID:", novo_administrador.id)
        print("E-mail:", novo_administrador.email)
        print("Perfil:", novo_administrador.perfil)

    except IntegrityError:
        banco.rollback()
        print("Não foi possível cadastrar: e-mail já existente.")

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()


if __name__ == "__main__":
    criar_administrador()
