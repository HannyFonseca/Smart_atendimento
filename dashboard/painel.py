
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
                "Data": atendimento.data_criacao
            }
            for atendimento in atendimentos
        ]

        return pd.DataFrame(dados)

    finally:
        banco.close()


st.title("📊 Smart Atendimento")
st.subheader("Painel de gerenciamento de atendimentos")

df = carregar_atendimentos()


# Indicadores gerais
st.write("### Visão geral")

col1, col2, col3, col4 = st.columns(4)

total = len(df)

novos = (df["Status"] == "Novo").sum() if not df.empty else 0
em_atendimento = (df["Status"] == "Em atendimento").sum() if not df.empty else 0
concluidos = (df["Status"] == "Concluído").sum() if not df.empty else 0

col1.metric("Total de atendimentos", total)
col2.metric("Novos", novos)
col3.metric("Em atendimento", em_atendimento)
col4.metric("Concluídos", concluidos)

# Gráfico de atendimentos por departamento
st.write("### Atendimentos por departamento")

if not df.empty:
    dados_departamento = df["Departamento"].value_counts().reset_index()
    dados_departamento.columns = ["Departamento", "Quantidade"]

    grafico_departamento = px.bar(
        dados_departamento,
        x="Departamento",
        y="Quantidade",
        color="Departamento",
        title="Chamados por departamento"
    )

    st.plotly_chart(grafico_departamento, use_container_width=True)

# Gráfico de atendimentos por prioridade
st.write("### Atendimentos por prioridade")

if not df.empty:
    dados_prioridade = df["Prioridade"].value_counts().reset_index()
    dados_prioridade.columns = ["Prioridade", "Quantidade"]

    grafico_prioridade = px.pie(
        dados_prioridade,
        names="Prioridade",
        values="Quantidade",
        title="Distribuição por prioridade",
        hole=0.4
    )

    st.plotly_chart(grafico_prioridade, use_container_width=True)

# Filtros de atendimentos
st.write("### Filtros")

if not df.empty:
    col1, col2 = st.columns(2)

    departamentos = ["Todos"] + sorted(df["Departamento"].dropna().unique().tolist())
    prioridades = ["Todas"] + sorted(df["Prioridade"].dropna().unique().tolist())

    departamento_selecionado = col1.selectbox(
        "Filtrar por departamento",
        departamentos
    )

    prioridade_selecionada = col2.selectbox(
        "Filtrar por prioridade",
        prioridades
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

    st.write("### Atendimentos registrados")
    st.dataframe(df_filtrado, use_container_width=True)

else:
    st.info("Ainda não existem atendimentos registrados.")
