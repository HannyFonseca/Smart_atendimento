
import re

import pytest
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import api.main as api_main
import seguranca.autenticacao as autenticacao

from banco_de_dados.conexao import Base
from banco_de_dados.modelos import Operador
from seguranca.senhas import (
    gerar_hash_senha,
    verificar_senha
)


@pytest.fixture
def ambiente_autenticacao(monkeypatch):

    # Cria um banco SQLite exclusivo para os testes
    engine_teste = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine_teste)

    SessaoTeste = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine_teste
    )

    # Substitui as conexões reais pelas conexões de teste
    monkeypatch.setattr(
        api_main,
        "SessionLocal",
        SessaoTeste
    )

    monkeypatch.setattr(
        autenticacao,
        "SessionLocal",
        SessaoTeste
    )

    banco = SessaoTeste()

    administrador = Operador(
        nome="Administrador Teste",
        email="admin@exemplo.com",
        senha_hash=gerar_hash_senha("SenhaAdminTeste123!"),
        perfil="administrador",
        ativo=True
    )

    atendente = Operador(
        nome="Atendente Teste",
        email="atendente@exemplo.com",
        senha_hash=gerar_hash_senha("SenhaAtendente123!"),
        perfil="atendente",
        ativo=True
    )

    operador_inativo = Operador(
        nome="Operador Inativo",
        email="inativo@exemplo.com",
        senha_hash=gerar_hash_senha("SenhaInativo123!"),
        perfil="atendente",
        ativo=False
    )

    banco.add_all([
        administrador,
        atendente,
        operador_inativo
    ])

    banco.commit()

    ids = {
        "administrador": administrador.id,
        "atendente": atendente.id,
        "inativo": operador_inativo.id
    }

    banco.close()

    with TestClient(api_main.app) as cliente:
        yield {
            "cliente": cliente,
            "ids": ids,
            "sessao": SessaoTeste
        }

    Base.metadata.drop_all(bind=engine_teste)
    engine_teste.dispose()


def obter_csrf(html):

    resultado = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        html
    )

    assert resultado is not None

    return resultado.group(1)


def fazer_login(cliente, email, senha):

    pagina = cliente.get("/login")

    token = obter_csrf(pagina.text)

    return cliente.post(
        "/login",
        data={
            "email": email,
            "senha": senha,
            "csrf_token": token
        },
        follow_redirects=False
    )


def test_visitante_nao_acessa_dashboard(ambiente_autenticacao):

    cliente = ambiente_autenticacao["cliente"]

    resposta = cliente.get(
        "/dashboard",
        follow_redirects=False
    )

    assert resposta.status_code == 303
    assert resposta.headers["location"] == "/login"


def test_login_administrador(ambiente_autenticacao):

    cliente = ambiente_autenticacao["cliente"]

    resposta = fazer_login(
        cliente,
        "admin@exemplo.com",
        "SenhaAdminTeste123!"
    )

    assert resposta.status_code == 303
    assert resposta.headers["location"] == "/dashboard"

    pagina = cliente.get("/operadores")

    assert pagina.status_code == 200
    assert "Administrador Teste" in pagina.text


def test_rejeitar_senha_incorreta(ambiente_autenticacao):

    cliente = ambiente_autenticacao["cliente"]

    resposta = fazer_login(
        cliente,
        "admin@exemplo.com",
        "SenhaErrada123!"
    )

    assert resposta.status_code == 401
    assert "E-mail ou senha inválidos." in resposta.text


def test_bloquear_login_de_operador_inativo(
    ambiente_autenticacao
):

    cliente = ambiente_autenticacao["cliente"]

    resposta = fazer_login(
        cliente,
        "inativo@exemplo.com",
        "SenhaInativo123!"
    )

    assert resposta.status_code == 401
    assert "E-mail ou senha inválidos." in resposta.text


def test_atendente_nao_acessa_area_administrativa(
    ambiente_autenticacao
):

    cliente = ambiente_autenticacao["cliente"]

    resposta = fazer_login(
        cliente,
        "atendente@exemplo.com",
        "SenhaAtendente123!"
    )

    assert resposta.status_code == 303

    resposta = cliente.get("/operadores")

    assert resposta.status_code == 403


def test_rejeitar_token_csrf_invalido(
    ambiente_autenticacao
):

    cliente = ambiente_autenticacao["cliente"]

    pagina = cliente.get("/login")

    assert pagina.status_code == 200

    resposta = cliente.post(
        "/login",
        data={
            "email": "admin@exemplo.com",
            "senha": "SenhaAdminTeste123!",
            "csrf_token": "token-invalido"
        },
        follow_redirects=False
    )

    assert resposta.status_code == 403


def test_logout_encerra_sessao(ambiente_autenticacao):

    cliente = ambiente_autenticacao["cliente"]

    login = fazer_login(
        cliente,
        "admin@exemplo.com",
        "SenhaAdminTeste123!"
    )

    assert login.status_code == 303

    pagina = cliente.get("/operadores")

    token = obter_csrf(pagina.text)

    resposta = cliente.post(
        "/logout",
        data={
            "csrf_token": token
        },
        follow_redirects=False
    )

    assert resposta.status_code == 303
    assert resposta.headers["location"] == "/login"

    dashboard = cliente.get(
        "/dashboard",
        follow_redirects=False
    )

    assert dashboard.status_code == 303
    assert dashboard.headers["location"] == "/login"

def test_administrador_cadastra_operador(ambiente_autenticacao):

    cliente = ambiente_autenticacao["cliente"]

    fazer_login(
        cliente,
        "admin@exemplo.com",
        "SenhaAdminTeste123!"
    )

    pagina = cliente.get("/operadores/novo")
    assert pagina.status_code == 200

    token = obter_csrf(pagina.text)

    senha = "NovaSenhaOperador123!"

    resposta = cliente.post(
        "/operadores",
        data={
            "nome": "Novo Operador",
            "email": "novo@exemplo.com",
            "senha": senha,
            "confirmar_senha": senha,
            "perfil": "atendente",
            "csrf_token": token
        },
        follow_redirects=False
    )

    assert resposta.status_code == 303

    banco = ambiente_autenticacao["sessao"]()

    try:
        operador = banco.query(Operador).filter(
            Operador.email == "novo@exemplo.com"
        ).first()

        assert operador is not None
        assert operador.perfil == "atendente"
        assert operador.ativo is True
        assert operador.senha_hash != senha
        assert verificar_senha(senha, operador.senha_hash)

    finally:
        banco.close()


def test_impedir_cadastro_com_email_duplicado(
    ambiente_autenticacao
):

    cliente = ambiente_autenticacao["cliente"]

    fazer_login(
        cliente,
        "admin@exemplo.com",
        "SenhaAdminTeste123!"
    )

    pagina = cliente.get("/operadores/novo")
    token = obter_csrf(pagina.text)

    resposta = cliente.post(
        "/operadores",
        data={
            "nome": "Operador Duplicado",
            "email": "admin@exemplo.com",
            "senha": "SenhaDuplicada123!",
            "confirmar_senha": "SenhaDuplicada123!",
            "perfil": "atendente",
            "csrf_token": token
        }
    )

    assert resposta.status_code == 409
    assert "já está cadastrado" in resposta.text


def test_administrador_edita_operador(
    ambiente_autenticacao
):

    cliente = ambiente_autenticacao["cliente"]

    fazer_login(
        cliente,
        "admin@exemplo.com",
        "SenhaAdminTeste123!"
    )

    banco = ambiente_autenticacao["sessao"]()

    try:
        operador_original = banco.query(Operador).filter(
            Operador.id == ambiente_autenticacao["ids"]["atendente"]
        ).first()

        hash_original = operador_original.senha_hash

    finally:
        banco.close()

    pagina = cliente.get("/operadores/2/editar")

    assert pagina.status_code == 200

    token = obter_csrf(pagina.text)

    resposta = cliente.post(
        "/operadores/2/editar",
        data={
            "nome": "Atendente Atualizado",
            "email": "atendente.atualizado@exemplo.com",
            "perfil": "atendente",
            "csrf_token": token
        },
        follow_redirects=False
    )

    assert resposta.status_code == 303

    banco = ambiente_autenticacao["sessao"]()

    try:
        operador = banco.query(Operador).filter(
            Operador.id == 2
        ).first()

        assert operador.nome == "Atendente Atualizado"
        assert operador.email == "atendente.atualizado@exemplo.com"
        assert operador.perfil == "atendente"
        assert operador.senha_hash == hash_original

    finally:
        banco.close()


def test_administrador_bloqueia_e_reativa_operador(
    ambiente_autenticacao
):

    cliente = ambiente_autenticacao["cliente"]

    fazer_login(
        cliente,
        "admin@exemplo.com",
        "SenhaAdminTeste123!"
    )

    pagina = cliente.get("/operadores")
    token = obter_csrf(pagina.text)

    resposta = cliente.post(
        "/operadores/2/status",
        data={
            "acao": "desativar",
            "csrf_token": token
        },
        follow_redirects=False
    )

    assert resposta.status_code == 303

    banco = ambiente_autenticacao["sessao"]()

    try:
        operador = banco.query(Operador).filter(
            Operador.id == 2
        ).first()

        assert operador.ativo is False

    finally:
        banco.close()

    pagina = cliente.get("/operadores")
    token = obter_csrf(pagina.text)

    resposta = cliente.post(
        "/operadores/2/status",
        data={
            "acao": "ativar",
            "csrf_token": token
        },
        follow_redirects=False
    )

    assert resposta.status_code == 303

    banco = ambiente_autenticacao["sessao"]()

    try:
        operador = banco.query(Operador).filter(
            Operador.id == 2
        ).first()

        assert operador.ativo is True

    finally:
        banco.close()
