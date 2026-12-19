
import json
from types import SimpleNamespace

from inteligencia_artificial.classificador import classificar_mensagem


def criar_resposta_ia(resultado):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps(resultado)
                )
            )
        ]
    )


def test_classificacao_com_sucesso(monkeypatch):
    cliente_falso = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: criar_resposta_ia({
                    "departamento": "Financeiro",
                    "prioridade": "Alta",
                    "confianca": 0.99
                })
            )
        )
    )

    monkeypatch.setattr(
        "inteligencia_artificial.classificador.conectar_groq",
        lambda: cliente_falso
    )

    resultado = classificar_mensagem("Problema urgente com pagamento.")

    assert resultado["departamento"] == "Financeiro"
    assert resultado["prioridade"] == "Alta"
    assert resultado["encaminhar_humano"] is False


def test_confianca_baixa_encaminha_para_humano(monkeypatch):
    cliente_falso = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: criar_resposta_ia({
                    "departamento": "Comercial",
                    "prioridade": "Baixa",
                    "confianca": 0.40
                })
            )
        )
    )

    monkeypatch.setattr(
        "inteligencia_artificial.classificador.conectar_groq",
        lambda: cliente_falso
    )

    resultado = classificar_mensagem("Tenho uma dúvida.")

    assert resultado["encaminhar_humano"] is True
    assert resultado["departamento"] == "Pendente"


def test_falha_na_conexao_encaminha_para_humano(monkeypatch):
    def falhar_conexao():
        raise Exception("Falha simulada")

    monkeypatch.setattr(
        "inteligencia_artificial.classificador.conectar_groq",
        falhar_conexao
    )

    resultado = classificar_mensagem("Preciso de ajuda.")

    assert resultado["encaminhar_humano"] is True
    assert resultado["prioridade"] == "Pendente"
