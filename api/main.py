
import logging
import os
import secrets
import re
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_
from pathlib import Path
from starlette.middleware.sessions import SessionMiddleware
from banco_de_dados import modelos
from banco_de_dados.conexao import Base, engine, SessionLocal
from banco_de_dados.modelos import (
    Atendimento,
    HistoricoAtendimento,
    Operador
)
from banco_de_dados.migracoes import (
    migrar_whatsapp_message_id,
    migrar_processamento_status
)
from seguranca.autenticacao import (
    autenticar_operador,
    obter_token_csrf,
    validar_token_csrf,
    obter_operador_atual,
    obter_administrador_atual
)

from seguranca.senhas import gerar_hash_senha
from dotenv import load_dotenv
from seguranca.autenticacao import (
    autenticar_operador,
    obter_token_csrf,
    validar_token_csrf,
    obter_operador_atual
)
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    Request,
    Form
)
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.security import APIKeyHeader
from atendimento_humano.contingencia import (
    listar_atendimentos_pendentes,
    assumir_atendimento,
    finalizar_atendimento
)
from pydantic import BaseModel, Field, field_validator

from recebimento.receber_mensagem import receber_mensagem
from integracoes.whatsapp.webhook import router as whatsapp_router


# ==========================================
# CONFIGURAÇÕES INICIAIS
# ==========================================

load_dotenv()

API_DIR = Path(__file__).resolve().parent

Base.metadata.create_all(bind=engine)

migrar_whatsapp_message_id()
migrar_processamento_status()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==========================================
# CONFIGURAÇÃO DOS TEMPLATES E ARQUIVOS CSS
# ==========================================
# ==========================================
# CONFIGURAÇÃO DAS SESSÕES
# ==========================================

SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if not SESSION_SECRET_KEY or len(SESSION_SECRET_KEY) < 32:
    raise RuntimeError(
        "SESSION_SECRET_KEY não configurada corretamente no .env"
    )

SESSION_HTTPS_ONLY = (
    os.getenv("SESSION_HTTPS_ONLY", "false").lower() == "true"
)
templates = Jinja2Templates(
    directory=str(API_DIR / "templates")
)


# ==========================================
# AUTENTICAÇÃO DA API
# ==========================================

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


# ==========================================
# APLICAÇÃO FASTAPI
# ==========================================

app = FastAPI(
    title="Smart Atendimento",
    description="API de recebimento e direcionamento inteligente de atendimentos",
    version="1.0.0"
)
# ==========================================
# MIDDLEWARE DE SESSÃO
# ==========================================

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="smart_atendimento_session",
    max_age=8 * 60 * 60,
    same_site="lax",
    https_only=SESSION_HTTPS_ONLY
)
app.mount(
    "/static",
    StaticFiles(directory=str(API_DIR / "static")),
    name="static"
)

app.include_router(whatsapp_router)


# ==========================================
# MODELO DE RECEBIMENTO
# ==========================================

class MensagemRequest(BaseModel):
    cliente: str = Field(min_length=1, max_length=100)
    mensagem: str = Field(min_length=1, max_length=5000)

    @field_validator("cliente", "mensagem")
    @classmethod
    def validar_texto(cls, valor: str) -> str:
        valor = valor.strip()

        if not valor:
            raise ValueError("O campo não pode estar vazio.")

        return valor


# ==========================================
# VERIFICAÇÃO DA CHAVE DE API
# ==========================================

def verificar_chave_api(
    chave_recebida: str | None = Depends(api_key_header)
):
    chave_configurada = os.getenv("SMART_ATENDIMENTO_API_KEY")

    if not chave_configurada:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Autenticação da API não está configurada."
        )

    if not chave_recebida or not secrets.compare_digest(
        chave_recebida.encode("utf-8"),
        chave_configurada.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chave de API ausente ou inválida."
        )


# ==========================================
# ROTA PRINCIPAL DA API
# ==========================================

# ==========================================
# LOGIN DOS OPERADORES
# ==========================================

@app.get("/login", response_class=HTMLResponse)
def pagina_login(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "erro": "",
            "csrf_token": obter_token_csrf(request)
        }
    )


@app.post("/login", response_class=HTMLResponse)
def realizar_login(
    request: Request,
    email: str = Form(...),
    senha: str = Form(...),
    csrf_token: str = Form(...)
):

    validar_token_csrf(request, csrf_token)

    banco = SessionLocal()

    try:
        operador = autenticar_operador(
            banco=banco,
            email=email,
            senha=senha
        )

        if operador is None:
            return templates.TemplateResponse(
                request=request,
                name="login.html",
                context={
                    "erro": "E-mail ou senha inválidos.",
                    "csrf_token": obter_token_csrf(request)
                },
                status_code=401
            )

        # Renova a sessão após autenticação
        request.session.clear()
        request.session["operador_id"] = operador.id

        # Cria um novo token CSRF
        novo_token = obter_token_csrf(request)

        logger.info(
            "Operador autenticado. ID: %s",
            operador.id
        )

        return RedirectResponse(
            url="/dashboard",
            status_code=303
        )

    finally:
        banco.close()

# ==========================================
# LOGOUT DOS OPERADORES
# ==========================================

@app.post("/logout")
def realizar_logout(
    request: Request,
    csrf_token: str = Form(...),
    operador: Operador = Depends(obter_operador_atual)
):
    # Valida a origem da solicitação
    validar_token_csrf(request, csrf_token)

    # Encerra a sessão do operador
    request.session.clear()

    logger.info(
        "Operador %s encerrou a sessão.",
        operador.nome
    )

    return RedirectResponse(
        url="/login",
        status_code=303
    )

# ==========================================
# GERENCIAMENTO DE OPERADORES
# ==========================================

@app.get("/operadores", response_class=HTMLResponse)
def listar_operadores(
    request: Request,
    administrador: Operador = Depends(obter_administrador_atual)
):
    banco = SessionLocal()

    try:
        registros = banco.query(Operador).order_by(
            Operador.nome.asc()
        ).all()

        operadores = []

        for operador in registros:
            operadores.append({
                "id": operador.id,
                "nome": operador.nome,
                "email": operador.email,
                "perfil": operador.perfil,
                "ativo": operador.ativo,
                "data_criacao": (
                    operador.data_criacao.strftime("%d/%m/%Y")
                    if operador.data_criacao
                    else "Não informada"
                )
            })

        return templates.TemplateResponse(
            request=request,
            name="operadores.html",
            context={
                "operadores": operadores,
                "total_operadores": len(operadores),
                "administrador": administrador,
                "csrf_token": obter_token_csrf(request)
            }
        )

    finally:
        banco.close()

# ==========================================
# ABRIR FORMULÁRIO DE NOVO OPERADOR
# ==========================================

@app.get("/operadores/novo", response_class=HTMLResponse)
def abrir_novo_operador(
    request: Request,
    administrador: Operador = Depends(obter_administrador_atual)
):
    return templates.TemplateResponse(
        request=request,
        name="operador_novo.html",
        context={
            "erro": "",
            "dados": {},
            "csrf_token": obter_token_csrf(request)
        }
    )


# ==========================================
# CADASTRAR NOVO OPERADOR
# ==========================================

@app.post("/operadores", response_class=HTMLResponse)
def criar_operador(
    request: Request,
    nome: str = Form(...),
    email: str = Form(...),
    senha: str = Form(...),
    confirmar_senha: str = Form(...),
    perfil: str = Form(...),
    csrf_token: str = Form(...),
    administrador: Operador = Depends(obter_administrador_atual)
):
    validar_token_csrf(request, csrf_token)

    nome = nome.strip()
    email = email.strip().lower()

    dados = {
        "nome": nome,
        "email": email
    }

    # Função para apresentar mensagens de validação
    def retornar_erro(mensagem, codigo=400):
        return templates.TemplateResponse(
            request=request,
            name="operador_novo.html",
            context={
                "erro": mensagem,
                "dados": dados,
                "csrf_token": obter_token_csrf(request)
            },
            status_code=codigo
        )

    # Valida nome
    if not nome or len(nome) > 100:
        return retornar_erro("Informe um nome válido.")

    # Valida e-mail
    if (
        len(email) > 255
        or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        )
    ):
        return retornar_erro("Informe um e-mail válido.")

    # Valida perfil
    if perfil not in {"administrador", "atendente"}:
        return retornar_erro("Perfil de acesso inválido.")

    # Valida senha
    if len(senha) < 12 or len(senha) > 128:
        return retornar_erro(
            "A senha deve possuir entre 12 e 128 caracteres."
        )

    if senha != confirmar_senha:
        return retornar_erro("As senhas não correspondem.")

    banco = SessionLocal()

    try:
        # Impede cadastro com e-mail duplicado
        existente = banco.query(Operador).filter(
            Operador.email == email
        ).first()

        if existente:
            return retornar_erro(
                "Este e-mail já está cadastrado.",
                409
            )

        # Cria o novo operador
        novo_operador = Operador(
            nome=nome,
            email=email,
            senha_hash=gerar_hash_senha(senha),
            perfil=perfil,
            ativo=True
        )

        banco.add(novo_operador)
        banco.commit()
        banco.refresh(novo_operador)

        logger.info(
            "Operador %s cadastrado pelo administrador %s.",
            novo_operador.id,
            administrador.id
        )

        return RedirectResponse(
            url="/operadores",
            status_code=303
        )

    except IntegrityError:
        banco.rollback()

        return retornar_erro(
            "Este e-mail já está cadastrado.",
            409
        )

    except Exception:
        banco.rollback()

        logger.exception("Erro ao cadastrar operador.")

        raise HTTPException(
            status_code=500,
            detail="Não foi possível cadastrar o operador."
        ) from None

    finally:
        banco.close()

# ==========================================
# ATIVAR E DESATIVAR OPERADORES
# ==========================================

@app.post("/operadores/{operador_id}/status")
def atualizar_status_operador(
    request: Request,
    operador_id: int,
    acao: str = Form(...),
    csrf_token: str = Form(...),
    administrador: Operador = Depends(obter_administrador_atual)
):
    validar_token_csrf(request, csrf_token)

    banco = SessionLocal()

    try:
        operador = banco.query(Operador).filter(
            Operador.id == operador_id
        ).first()

        if operador is None:
            raise HTTPException(
                status_code=404,
                detail="Operador não encontrado."
            )

        if acao == "desativar":

            # Impede bloquear a própria conta
            if operador.id == administrador.id:
                raise HTTPException(
                    status_code=400,
                    detail="Você não pode desativar sua própria conta."
                )

            # Impede bloquear o último administrador ativo
            if operador.perfil == "administrador" and operador.ativo:

                administradores_ativos = banco.query(
                    Operador
                ).filter(
                    Operador.perfil == "administrador",
                    Operador.ativo.is_(True)
                ).count()

                if administradores_ativos <= 1:
                    raise HTTPException(
                        status_code=400,
                        detail="Não é permitido desativar o último administrador ativo."
                    )

            operador.ativo = False

        elif acao == "ativar":
            operador.ativo = True

        else:
            raise HTTPException(
                status_code=400,
                detail="Ação inválida."
            )

        banco.commit()

        logger.info(
            "Operador %s atualizado para ativo=%s pelo administrador %s.",
            operador.id,
            operador.ativo,
            administrador.id
        )

        return RedirectResponse(
            url="/operadores",
            status_code=303
        )

    except HTTPException:
        banco.rollback()
        raise

    except Exception:
        banco.rollback()
        logger.exception("Erro ao atualizar situação do operador.")

        raise HTTPException(
            status_code=500,
            detail="Não foi possível atualizar o operador."
        ) from None

    finally:
        banco.close()

# ==========================================
# ABRIR EDIÇÃO DE OPERADOR
# ==========================================

@app.get(
    "/operadores/{operador_id}/editar",
    response_class=HTMLResponse
)
def abrir_edicao_operador(
    request: Request,
    operador_id: int,
    administrador: Operador = Depends(obter_administrador_atual)
):
    banco = SessionLocal()

    try:
        operador = banco.query(Operador).filter(
            Operador.id == operador_id
        ).first()

        if operador is None:
            raise HTTPException(
                status_code=404,
                detail="Operador não encontrado."
            )

        dados = {
            "id": operador.id,
            "nome": operador.nome,
            "email": operador.email,
            "perfil": operador.perfil
        }

        return templates.TemplateResponse(
            request=request,
            name="operador_editar.html",
            context={
                "operador": dados,
                "erro": "",
                "administrador": administrador,
                "csrf_token": obter_token_csrf(request)
            }
        )

    finally:
        banco.close()


# ==========================================
# SALVAR EDIÇÃO DE OPERADOR
# ==========================================

@app.post(
    "/operadores/{operador_id}/editar",
    response_class=HTMLResponse
)
def editar_operador(
    request: Request,
    operador_id: int,
    nome: str = Form(...),
    email: str = Form(...),
    perfil: str = Form(...),
    csrf_token: str = Form(...),
    administrador: Operador = Depends(obter_administrador_atual)
):
    validar_token_csrf(request, csrf_token)

    nome = nome.strip()
    email = email.strip().lower()

    banco = SessionLocal()

    try:
        operador = banco.query(Operador).filter(
            Operador.id == operador_id
        ).first()

        if operador is None:
            raise HTTPException(
                status_code=404,
                detail="Operador não encontrado."
            )

        dados = {
            "id": operador_id,
            "nome": nome,
            "email": email,
            "perfil": perfil
        }

        def retornar_erro(mensagem, codigo=400):
            return templates.TemplateResponse(
                request=request,
                name="operador_editar.html",
                context={
                    "operador": dados,
                    "erro": mensagem,
                    "administrador": administrador,
                    "csrf_token": obter_token_csrf(request)
                },
                status_code=codigo
            )

        # Validação do nome
        if not nome or len(nome) > 100:
            return retornar_erro("Informe um nome válido.")

        # Validação do e-mail
        if (
            len(email) > 255
            or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                email
            )
        ):
            return retornar_erro("Informe um e-mail válido.")

        # Validação do perfil
        if perfil not in {"administrador", "atendente"}:
            return retornar_erro("Perfil inválido.")

        # Impede que o administrador retire o próprio perfil
        if (
            operador.id == administrador.id
            and perfil != "administrador"
        ):
            return retornar_erro(
                "Você não pode alterar seu próprio perfil."
            )

        # Impede a remoção do último administrador ativo
        if (
            operador.perfil == "administrador"
            and operador.ativo
            and perfil != "administrador"
        ):
            administradores_ativos = banco.query(
                Operador
            ).filter(
                Operador.perfil == "administrador",
                Operador.ativo.is_(True)
            ).count()

            if administradores_ativos <= 1:
                return retornar_erro(
                    "Não é permitido remover o último administrador ativo."
                )

        # Verifica e-mail duplicado
        existente = banco.query(Operador).filter(
            Operador.email == email,
            Operador.id != operador_id
        ).first()

        if existente:
            return retornar_erro(
                "Este e-mail já está cadastrado.",
                409
            )

        # Atualiza os dados
        operador.nome = nome
        operador.email = email
        operador.perfil = perfil

        banco.commit()

        logger.info(
            "Operador %s atualizado pelo administrador %s.",
            operador.id,
            administrador.id
        )

        return RedirectResponse(
            url="/operadores",
            status_code=303
        )

    except HTTPException:
        banco.rollback()
        raise

    except IntegrityError:
        banco.rollback()

        raise HTTPException(
            status_code=409,
            detail="Este e-mail já está cadastrado."
        ) from None

    except Exception:
        banco.rollback()

        logger.exception("Erro ao editar operador.")

        raise HTTPException(
            status_code=500,
            detail="Não foi possível editar o operador."
        ) from None

    finally:
        banco.close()

@app.get("/")
def verificar_api():
    return {
        "status": "online",
        "mensagem": "API Smart Atendimento funcionando!"
    }


# ==========================================
# DASHBOARD HTML
# ==========================================

@app.get("/dashboard", response_class=HTMLResponse)
def exibir_dashboard(
    request: Request,
    operador: Operador = Depends(obter_operador_atual)
):

    banco = SessionLocal()

    try:
        registros = (
            banco.query(Atendimento)
            .order_by(Atendimento.id.desc())
            .all()
        )

        total = len(registros)

        novos = sum(
            1 for item in registros
            if item.status == "Novo"
        )

        em_atendimento = sum(
            1 for item in registros
            if item.status == "Em atendimento"
        )

        concluidos = sum(
            1 for item in registros
            if item.status == "Concluído"
        )

        # ==================================
        # ATENDIMENTOS POR DEPARTAMENTO
        # ==================================

        contagem_departamentos = {}

        for item in registros:
            departamento = item.departamento or "Não informado"

            contagem_departamentos[departamento] = (
                contagem_departamentos.get(departamento, 0) + 1
            )

        departamentos = []

        for nome, quantidade in sorted(
            contagem_departamentos.items(),
            key=lambda item: item[1],
            reverse=True
        ):
            percentual = round(
                quantidade / total * 100, 1
            ) if total else 0

            departamentos.append({
                "nome": nome,
                "quantidade": quantidade,
                "percentual": percentual
            })

        # ==================================
        # ATENDIMENTOS POR PRIORIDADE
        # ==================================

        classes_prioridade = {
            "Alta": "priority-high",
            "Média": "priority-medium",
            "Baixa": "priority-low"
        }

        contagem_prioridades = {}

        for item in registros:
            prioridade = item.prioridade or "Não informada"

            contagem_prioridades[prioridade] = (
                contagem_prioridades.get(prioridade, 0) + 1
            )

        prioridades = []

        for nome, quantidade in sorted(
            contagem_prioridades.items(),
            key=lambda item: item[1],
            reverse=True
        ):
            prioridades.append({
                "nome": nome,
                "quantidade": quantidade,
                "classe": classes_prioridade.get(nome, "")
            })

        # ==================================
        # HISTÓRICO DE ATENDIMENTOS
        # ==================================

        classes_status = {
            "Novo": "status-new",
            "Em atendimento": "status-progress",
            "Concluído": "status-completed"
        }

        atendimentos = []

        for item in registros[:10]:

            data = item.data_criacao

            if data:
                try:
                    data_formatada = data.strftime("%d/%m/%Y %H:%M")
                except (AttributeError, ValueError):
                    data_formatada = str(data)
            else:
                data_formatada = "Não informada"

            atendimentos.append({
                "id": item.id,
                "cliente": item.cliente,
                "departamento": item.departamento or "Não informado",
                "prioridade": item.prioridade or "Não informada",
                "prioridade_classe": classes_prioridade.get(
                    item.prioridade, ""
                ),
                "status": item.status or "Não informado",
                "status_classe": classes_status.get(
                    item.status, ""
                ),
                "data": data_formatada
            })

        # ==================================
        # ENVIO DOS DADOS PARA O HTML
        # ==================================

        return templates.TemplateResponse(
            request=request,
            name="dashboard.html",
            context={
                "total_atendimentos": total,
                "novos": novos,
                "em_atendimento": em_atendimento,
                "concluidos": concluidos,
                "departamentos": departamentos,
                "prioridades": prioridades,
                "atendimentos": atendimentos,
                "csrf_token": obter_token_csrf(request)
            }
        )

    finally:
        banco.close()


# ==========================================
# RECEBIMENTO DE ATENDIMENTOS PELA API
# ==========================================

# ==========================================
# CONSULTA E FILTROS DE ATENDIMENTOS
# ==========================================

@app.get("/atendimentos", response_class=HTMLResponse)
def listar_atendimentos(
    request: Request,
    busca: str = "",
    departamento: str = "",
    prioridade: str = "",
    status: str = "",
    operador: Operador = Depends(obter_operador_atual)
):
    banco = SessionLocal()

    try:
        # Consulta inicial
        consulta = banco.query(Atendimento)

        # Pesquisa por cliente ou mensagem
        if busca.strip():
            termo = f"%{busca.strip()}%"

            consulta = consulta.filter(
                or_(
                    Atendimento.cliente.ilike(termo),
                    Atendimento.mensagem.ilike(termo)
                )
            )

        # Filtro por departamento
        if departamento:
            consulta = consulta.filter(
                Atendimento.departamento == departamento
            )

        # Filtro por prioridade
        if prioridade:
            consulta = consulta.filter(
                Atendimento.prioridade == prioridade
            )

        # Filtro por situação
        if status:
            consulta = consulta.filter(
                Atendimento.status == status
            )

        registros = consulta.order_by(
            Atendimento.id.desc()
        ).all()

        # Opções disponíveis para os filtros
        departamentos = [
            item[0]
            for item in banco.query(
                Atendimento.departamento
            ).filter(
                Atendimento.departamento.isnot(None)
            ).distinct().order_by(
                Atendimento.departamento
            ).all()
        ]

        prioridades_opcoes = [
            item[0]
            for item in banco.query(
                Atendimento.prioridade
            ).filter(
                Atendimento.prioridade.isnot(None)
            ).distinct().order_by(
                Atendimento.prioridade
            ).all()
        ]

        status_opcoes = [
            item[0]
            for item in banco.query(
                Atendimento.status
            ).filter(
                Atendimento.status.isnot(None)
            ).distinct().order_by(
                Atendimento.status
            ).all()
        ]

        # Classes visuais
        classes_prioridade = {
            "Alta": "priority-high",
            "Média": "priority-medium",
            "Baixa": "priority-low"
        }

        classes_status = {
            "Novo": "status-new",
            "Em atendimento": "status-progress",
            "Concluído": "status-completed"
        }

        atendimentos = []

        for item in registros:

            data = item.data_criacao

            if data:
                try:
                    data_formatada = data.strftime("%d/%m/%Y %H:%M")
                except (AttributeError, ValueError):
                    data_formatada = str(data)
            else:
                data_formatada = "Não informada"

            atendimentos.append({
                "id": item.id,
                "cliente": item.cliente,
                "mensagem": item.mensagem,
                "departamento": item.departamento or "Não informado",
                "prioridade": item.prioridade or "Não informada",
                "prioridade_classe": classes_prioridade.get(
                    item.prioridade, ""
                ),
                "status": item.status or "Não informado",
                "status_classe": classes_status.get(
                    item.status, ""
                ),
                "data": data_formatada
            })

        return templates.TemplateResponse(
            request=request,
            name="atendimentos.html",
            context={
                "atendimentos": atendimentos,
                "quantidade_atendimentos": len(registros),
                "departamentos": departamentos,
                "prioridades_opcoes": prioridades_opcoes,
                "status_opcoes": status_opcoes,
                "busca": busca,
                "departamento_selecionado": departamento,
                "prioridade_selecionada": prioridade,
                "status_selecionado": status
            }
        )

    finally:
        banco.close()

# ==========================================
# PÁGINA DE ATENDIMENTO HUMANO
# ==========================================

@app.get("/atendimento-humano", response_class=HTMLResponse)
def pagina_atendimento_humano(
    request: Request,
    mensagem: str = "",
    erro: str = "",
    operador: Operador = Depends(obter_operador_atual)
):
    # Busca os chamados que aguardam intervenção humana.
    pendentes_db = listar_atendimentos_pendentes()

    banco = SessionLocal()

    try:
        # Busca os chamados que já foram assumidos.
        em_andamento_db = banco.query(Atendimento).filter(
            Atendimento.fila == "Atendimento Humano",
            Atendimento.status == "Em atendimento"
        ).order_by(
            Atendimento.id.desc()
        ).all()

        classes_prioridade = {
            "Alta": "priority-high",
            "Média": "priority-medium",
            "Baixa": "priority-low"
        }

        def preparar_atendimentos(registros):
            resultado = []

            for item in registros:
                data = item.data_criacao

                if data:
                    try:
                        data_formatada = data.strftime(
                            "%d/%m/%Y %H:%M"
                        )
                    except (AttributeError, ValueError):
                        data_formatada = str(data)
                else:
                    data_formatada = "Não informada"

                prioridade = item.prioridade or "Não informada"

                resultado.append({
                    "id": item.id,
                    "cliente": item.cliente,
                    "mensagem": item.mensagem,
                    "prioridade": prioridade,
                    "prioridade_classe": classes_prioridade.get(
                        prioridade, ""
                    ),
                    "data": data_formatada
                })

            return resultado

        pendentes = preparar_atendimentos(pendentes_db)

        em_atendimento = preparar_atendimentos(
            em_andamento_db
        )

        return templates.TemplateResponse(
            request=request,
            name="atendimento_humano.html",
            context={
                "pendentes": pendentes,
                "em_atendimento": em_atendimento,
                "total_pendentes": len(pendentes),
                "total_em_atendimento": len(em_atendimento),
                "mensagem": mensagem,
                "erro": erro,
                "csrf_token": obter_token_csrf(request)
            }
        )

    finally:
        banco.close()


# ==========================================
# ABRIR FORMULÁRIO DE EDIÇÃO
# ==========================================

@app.get(
    "/atendimentos/{atendimento_id}/editar",
    response_class=HTMLResponse
)
def abrir_edicao_atendimento(
    request: Request,
    atendimento_id: int,
    erro: str = "",
    operador: Operador = Depends(obter_operador_atual)
):
    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id
        ).first()

        if atendimento is None:
            raise HTTPException(
                status_code=404,
                detail="Atendimento não encontrado."
            )

        mensagem_erro = ""

        if erro == "1":
            mensagem_erro = (
                "Confira os campos e os valores informados."
            )

        return templates.TemplateResponse(
            request=request,
            name="atendimento_editar.html",
            context={
                "atendimento": atendimento,
                "erro": mensagem_erro,
                "csrf_token": obter_token_csrf(request)
            }
        )

    finally:
        banco.close()


# ==========================================
# SALVAR ALTERAÇÕES DO ATENDIMENTO
# ==========================================

@app.post("/atendimentos/{atendimento_id}/editar")
def salvar_edicao_atendimento(
    request: Request,
    atendimento_id: int,
    departamento: str = Form(...),
    fila: str = Form(...),
    prioridade: str = Form(...),
    status: str = Form(...),
    csrf_token: str = Form(...),
    operador: Operador = Depends(obter_operador_atual)
):
    validar_token_csrf(request, csrf_token)

    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id
        ).first()

        if atendimento is None:
            raise HTTPException(
                status_code=404,
                detail="Atendimento não encontrado."
            )

        departamento = departamento.strip()
        fila = fila.strip()

        prioridades_validas = {
            "Alta", "Média", "Baixa", "Pendente"
        }

        status_validos = {
            "Novo", "Em atendimento", "Concluído"
        }

        if (
            not departamento
            or not fila
            or len(departamento) > 100
            or len(fila) > 100
            or prioridade not in prioridades_validas
            or status not in status_validos
        ):
            return RedirectResponse(
                url=f"/atendimentos/{atendimento_id}/editar?erro=1",
                status_code=303
            )

        alteracoes = {
            "departamento": (
                atendimento.departamento,
                departamento
            ),
            "fila": (atendimento.fila, fila),
            "prioridade": (
                atendimento.prioridade,
                prioridade
            ),
            "status": (atendimento.status, status)
        }

        for campo, (valor_anterior, valor_novo) in alteracoes.items():
            if valor_anterior != valor_novo:
                banco.add(
                    HistoricoAtendimento(
                        atendimento_id=atendimento.id,
                        campo=campo,
                        valor_anterior=valor_anterior,
                        valor_novo=valor_novo,
                        responsavel=operador.nome
                    )
                )

        atendimento.departamento = departamento
        atendimento.fila = fila
        atendimento.prioridade = prioridade
        atendimento.status = status

        banco.commit()
        banco.refresh(atendimento)

        logger.info(
            "Atendimento %s atualizado pelo operador %s.",
            atendimento_id,
            operador.nome
        )

        return RedirectResponse(
            url=f"/atendimentos/{atendimento_id}",
            status_code=303
        )

    except HTTPException:
        banco.rollback()
        raise

    except Exception:
        banco.rollback()

        logger.exception(
            "Erro ao atualizar atendimento %s.",
            atendimento_id
        )

        raise HTTPException(
            status_code=500,
            detail="Não foi possível atualizar o atendimento."
        ) from None

    finally:
        banco.close()


# ==========================================
# ASSUMIR UM ATENDIMENTO
# ==========================================

@app.post("/atendimento-humano/{atendimento_id}/assumir")
def assumir_chamado(
    atendimento_id: int,
    request: Request,
    csrf_token: str = Form(...),
    operador: Operador = Depends(obter_operador_atual)
):
    validar_token_csrf(request, csrf_token)

    try:
        assumir_atendimento(
            atendimento_id,
            responsavel=operador.nome
        )

        return RedirectResponse(
            url="/atendimento-humano?mensagem=Chamado%20assumido%20com%20sucesso",
            status_code=303
        )

    except ValueError:
        return RedirectResponse(
            url="/atendimento-humano?erro=Chamado%20nao%20encontrado%20ou%20ja%20assumido",
            status_code=303
        )

    except Exception:
        logger.exception("Erro ao assumir atendimento.")

        return RedirectResponse(
            url="/atendimento-humano?erro=Falha%20ao%20assumir%20chamado",
            status_code=303
        )


# ==========================================
# FINALIZAR UM ATENDIMENTO
# ==========================================

@app.post("/atendimento-humano/{atendimento_id}/finalizar")
def finalizar_chamado(
    atendimento_id: int,
    request: Request,
    csrf_token: str = Form(...),
    operador: Operador = Depends(obter_operador_atual)
):
    validar_token_csrf(request, csrf_token)

    try:
        finalizar_atendimento(
            atendimento_id,
            responsavel=operador.nome
        )

        return RedirectResponse(
            url="/atendimento-humano?mensagem=Atendimento%20finalizado%20com%20sucesso",
            status_code=303
        )

    except ValueError:
        return RedirectResponse(
            url="/atendimento-humano?erro=Chamado%20nao%20encontrado%20ou%20nao%20esta%20em%20atendimento",
            status_code=303
        )

    except Exception:
        logger.exception("Erro ao finalizar atendimento.")

        return RedirectResponse(
            url="/atendimento-humano?erro=Falha%20ao%20finalizar%20atendimento",
            status_code=303
        )


# ==========================================
# DETALHES INDIVIDUAIS DO ATENDIMENTO
# ==========================================

@app.get("/atendimentos/{atendimento_id}", response_class=HTMLResponse)
def exibir_detalhes_atendimento(
    request: Request,
    atendimento_id: int,
    operador: Operador = Depends(obter_operador_atual)
):
    validar_token_csrf(request, csrf_token)
    banco = SessionLocal()

    try:
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id
        ).first()

        if atendimento is None:
            raise HTTPException(
                status_code=404,
                detail="Atendimento não encontrado."
            )

        # Formatação da data
        if atendimento.data_criacao:
            data_formatada = atendimento.data_criacao.strftime(
                "%d/%m/%Y às %H:%M"
            )
        else:
            data_formatada = "Não informada"

        # Classe visual do status
        classes_status = {
            "Novo": "status-new",
            "Em atendimento": "status-progress",
            "Concluído": "status-completed"
        }

        status_classe = classes_status.get(
            atendimento.status,
            ""
        )

        return templates.TemplateResponse(
            request=request,
            name="atendimento_detalhe.html",
            context={
                "atendimento": atendimento,
                "data_formatada": data_formatada,
                "status_classe": status_classe
            }
        )

    finally:
        banco.close()

# ==========================================
# HISTÓRICO DE ALTERAÇÕES DO ATENDIMENTO
# ==========================================

@app.get(
    "/atendimentos/{atendimento_id}/historico",
    response_class=HTMLResponse
)
def exibir_historico_atendimento(
    request: Request,
    atendimento_id: int,
    operador: Operador = Depends(obter_operador_atual)
):
    banco = SessionLocal()

    try:
        # Busca o atendimento
        atendimento = banco.query(Atendimento).filter(
            Atendimento.id == atendimento_id
        ).first()

        if atendimento is None:
            raise HTTPException(
                status_code=404,
                detail="Atendimento não encontrado."
            )

        # Busca as alterações registradas
        registros = banco.query(
            HistoricoAtendimento
        ).filter(
            HistoricoAtendimento.atendimento_id == atendimento_id
        ).order_by(
            HistoricoAtendimento.id.desc()
        ).all()

        historico = []

        for item in registros:

            if item.data_alteracao:
                data_formatada = item.data_alteracao.strftime(
                    "%d/%m/%Y às %H:%M:%S"
                )
            else:
                data_formatada = "Não informada"

            historico.append({
                "campo": item.campo,
                "valor_anterior": item.valor_anterior,
                "valor_novo": item.valor_novo,
                "responsavel": item.responsavel,
                "data_formatada": data_formatada
            })

        classes_status = {
            "Novo": "status-new",
            "Em atendimento": "status-progress",
            "Concluído": "status-completed"
        }

        return templates.TemplateResponse(
            request=request,
            name="historico_atendimento.html",
            context={
                "atendimento": atendimento,
                "historico": historico,
                "total_alteracoes": len(historico),
                "status_classe": classes_status.get(
                    atendimento.status,
                    ""
                )
            }
        )

    finally:
        banco.close()

@app.post("/atendimentos")
def criar_atendimento(
    dados: MensagemRequest,
    _: None = Depends(verificar_chave_api)
):
    try:
        resultado = receber_mensagem(
            dados.cliente,
            dados.mensagem
        )

        return resultado

    except Exception:
        logger.exception(
            "Erro inesperado ao processar atendimento."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível processar o atendimento. Tente novamente mais tarde."
        ) from None
