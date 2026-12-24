
from secrets import token_urlsafe
from hmac import compare_digest

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from banco_de_dados.conexao import SessionLocal
from banco_de_dados.modelos import Operador
from seguranca.senhas import verificar_senha


def obter_banco():
    """
    Fornece uma sessão do banco e garante seu fechamento.
    """

    banco = SessionLocal()

    try:
        yield banco
    finally:
        banco.close()


def autenticar_operador(
    banco: Session,
    email: str,
    senha: str
):
    """
    Verifica as credenciais e retorna o operador autorizado.
    """

    operador = banco.query(Operador).filter(
        Operador.email == email.strip().lower()
    ).first()

    if operador is None:
        return None

    if not operador.ativo:
        return None

    if not verificar_senha(senha, operador.senha_hash):
        return None

    return operador


def obter_operador_atual(
    request: Request,
    banco: Session = Depends(obter_banco)
):
    """
    Identifica o operador autenticado pela sessão.
    """

    operador_id = request.session.get("operador_id")

    if type(operador_id) is not int:
        raise HTTPException(
            status_code=303,
            headers={"Location": "/login"}
        )

    operador = banco.query(Operador).filter(
        Operador.id == operador_id,
        Operador.ativo.is_(True)
    ).first()

    if operador is None:
        request.session.clear()

        raise HTTPException(
            status_code=303,
            headers={"Location": "/login"}
        )

    return operador


def obter_token_csrf(request: Request) -> str:
    """
    Cria ou recupera o token de proteção CSRF da sessão.
    """

    token = request.session.get("csrf_token")

    if not isinstance(token, str):
        token = token_urlsafe(32)
        request.session["csrf_token"] = token

    return token


def validar_token_csrf(
    request: Request,
    token_recebido: str
):
    """
    Valida o token CSRF recebido pelo formulário.
    """

    token_sessao = request.session.get("csrf_token")

    if (
        not isinstance(token_sessao, str)
        or not token_recebido
        or not compare_digest(token_sessao, token_recebido)
    ):
        raise HTTPException(
            status_code=403,
            detail="Token de segurança inválido."
        )
def obter_administrador_atual(
    operador: Operador = Depends(obter_operador_atual)
):
    """
    Permite acesso somente aos administradores.
    """

    if operador.perfil != "administrador":
        raise HTTPException(
            status_code=403,
            detail="Acesso restrito aos administradores."
        )

    return operador
