import streamlit as st
import pandas as pd
import plotly.express as px

from banco_de_dados.conexao import SessionLocal
from banco_de_dados.modelos import Atendimento
from streamlit_autorefresh import st_autorefresh


st.set_page_config(
    page_title="Smart Atendimento",
    page_icon="📊",
    layout="wide"
)

# Atualização automática a cada 30 segundos.
st_autorefresh(
    interval=30_000,
    key="smart_atendimento_refresh"
)


def carregar_atendimentos():
    """
    Busca os atendimentos registrados no banco de dados.
    """

    banco = SessionLocal()

    try:
        atendimentos = banco.query(Atendimento).all()

        dados = [
            {
                "ID": atendimento.id,
                "Cliente": atendimento.cliente,
                "Mensagem": atendimento.mensagem,
                "Departamento": atendimento.departamento,
                "Prioridade": atendimento.prioridade,
                "Fila": atendimento.fila,
                "Status": atendimento.status,
                "Processamento": atendimento.processamento_status,
                "Data": atendimento.data_criacao
            }
            for atendimento in atendimentos
        ]

        return pd.DataFrame(
            dados,
            columns=[
                "ID",
                "Cliente",
                "Mensagem",
                "Departamento",
                "Prioridade",
                "Fila",
                "Status",
                "Processamento",
                "Data"
            ]
        )

    finally:
        banco.close()


# Título do dashboard.
st.title("📊 Smart Atendimento")
st.subheader("Painel de gerenciamento inteligente de atendimentos")

# Carregamento dos dados.
df = carregar_atendimentos()


# --------------------------------------------------
# INDICADORES GERAIS
# --------------------------------------------------

st.write("## Visão geral")

total = len(df)

novos = (df["Status"] == "Novo").sum()
em_atendimento = (df["Status"] == "Em atendimento").sum()
concluidos = (df["Status"] == "Concluído").sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total de atendimentos", total)
col2.metric("Novos", novos)
col3.metric("Em atendimento", em_atendimento)
col4.metric("Concluídos", concluidos)


# --------------------------------------------------
# INDICADORES DE PROCESSAMENTO DA IA
# --------------------------------------------------

st.write("## Processamento da inteligência artificial")

pendentes = (df["Processamento"] == "Pendente").sum()
processando = (df["Processamento"] == "Processando").sum()
erros = (df["Processamento"] == "Erro").sum()
processados = (df["Processamento"] == "Concluido").sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Pendentes", pendentes)
col2.metric("Processando", processando)
col3.metric("Com erro", erros)
col4.metric("Processados", processados)


# --------------------------------------------------
# GRÁFICOS
# --------------------------------------------------

st.write("## Indicadores de atendimento")

if not df.empty:

    col1, col2 = st.columns(2)

    with col1:
        dados_departamento = (
            df["Departamento"]
            .fillna("Não informado")
            .value_counts()
            .rename_axis("Departamento")
            .reset_index(name="Quantidade")
        )

        grafico_departamento = px.bar(
            dados_departamento,
            x="Departamento",
            y="Quantidade",
            color="Departamento",
            title="Atendimentos por departamento"
        )

        st.plotly_chart(
            grafico_departamento,
            use_container_width=True
        )

    with col2:
        dados_prioridade = (
            df["Prioridade"]
            .fillna("Não informada")
            .value_counts()
            .rename_axis("Prioridade")
            .reset_index(name="Quantidade")
        )

        grafico_prioridade = px.pie(
            dados_prioridade,
            names="Prioridade",
            values="Quantidade",
            title="Distribuição por prioridade",
            hole=0.4
        )

        st.plotly_chart(
            grafico_prioridade,
            use_container_width=True
        )


# --------------------------------------------------
# FILTROS
# --------------------------------------------------

st.write("## Filtros de atendimento")

if not df.empty:

    col1, col2, col3 = st.columns(3)

    departamentos = (
        ["Todos"] +
        sorted(df["Departamento"].dropna().unique().tolist())
    )

    prioridades = (
        ["Todas"] +
        sorted(df["Prioridade"].dropna().unique().tolist())
    )

    status_opcoes = (
        ["Todos"] +
        sorted(df["Status"].dropna().unique().tolist())
    )

    departamento_selecionado = col1.selectbox(
        "Departamento",
        departamentos
    )

    prioridade_selecionada = col2.selectbox(
        "Prioridade",
        prioridades
    )

    status_selecionado = col3.selectbox(
        "Situação do atendimento",
        status_opcoes
    )

    df_filtrado = df.copy()

    if departamento_selecionado != "Todos":
        df_filtrado = df_filtrado[
            df_filtrado["Departamento"] == departamento_selecionado
        ]

    if prioridade_selecionada != "Todas":
        df_filtrado = df_filtrado[
            df_filtrado["Prioridade"] == prioridade_selecionada
        ]

    if status_selecionado != "Todos":
        df_filtrado = df_filtrado[
            df_filtrado["Status"] == status_selecionado
        ]


    # --------------------------------------------------
    # HISTÓRICO DE ATENDIMENTOS
    # --------------------------------------------------

    st.write("## Histórico de atendimentos")

    st.dataframe(
        df_filtrado.sort_values(
            by="ID",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"Exibindo {len(df_filtrado)} de {total} atendimentos."
    )

else:
    st.info("Ainda não existem atendimentos registrados.")