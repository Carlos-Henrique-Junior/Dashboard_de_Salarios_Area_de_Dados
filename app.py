import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from pipeline.parquet import ler as ler_silver

# ================================
# CONFIGURAÇÃO DA PÁGINA
# ================================
st.set_page_config(
    page_title="Dashboard de Salários - Área de Dados",
    page_icon="📊",
    layout="wide",
)

RAIZ = Path(__file__).parent
ARQUIVO_DADOS = RAIZ / "dados-imersao-final.csv"
DIR_SILVER = RAIZ / "data" / "silver"
RELATORIO_QUALIDADE = RAIZ / "data" / "qualidade.json"
COLUNAS_FILTRO = ["ano", "senioridade", "contrato", "tamanho_empresa"]


# ================================
# FUNÇÃO PARA CARREGAR DADOS
# ================================
@st.cache_data
def carregar_dados() -> tuple[pd.DataFrame, str]:
    """Prefere a Silver (parquet particionado); cai no CSV bruto se ela não existir."""
    if DIR_SILVER.exists():
        return ler_silver(DIR_SILVER), "silver"
    return pd.read_csv(ARQUIVO_DADOS), "bruto"


@st.cache_data
def carregar_relatorio_qualidade() -> dict | None:
    if not RELATORIO_QUALIDADE.exists():
        return None
    return json.loads(RELATORIO_QUALIDADE.read_text(encoding="utf-8"))


# ================================
# FILTROS NA SIDEBAR
# ================================
def aplicar_filtros(data: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("🔍 Filtros")
    filtros = {}
    for coluna in COLUNAS_FILTRO:
        valores = sorted(data[coluna].unique())
        filtros[coluna] = st.sidebar.multiselect(
            coluna.capitalize(), valores, default=valores
        )
    mascara = pd.Series(True, index=data.index)
    for coluna in COLUNAS_FILTRO:
        mascara &= data[coluna].isin(filtros[coluna])
    return data[mascara]


def exibir_origem(fonte: str, relatorio: dict | None) -> None:
    st.sidebar.divider()
    st.sidebar.subheader("🧪 Qualidade dos dados")
    if fonte == "silver":
        st.sidebar.caption("Fonte: Silver (parquet particionado por ano).")
    else:
        st.sidebar.caption(
            "Fonte: CSV bruto — rode `python -m pipeline` para usar a Silver."
        )
    if not relatorio:
        return
    st.sidebar.metric("Duplicatas removidas", f"{relatorio['duplicatas_removidas']:,}")
    st.sidebar.caption(
        f"{relatorio['linhas_brutas']:,} linhas brutas → "
        f"{relatorio['linhas_silver']:,} na Silver · "
        f"{relatorio['linhas_quarentena']:,} em quarentena"
    )
    if relatorio["linhas_quarentena"]:
        motivos = ", ".join(
            f"{motivo} ({total})"
            for motivo, total in relatorio["quarentena_por_motivo"].items()
        )
        st.sidebar.caption(f"Motivos: {motivos}")


# ================================
# MÉTRICAS PRINCIPAIS
# ================================
def exibir_metricas(data: pd.DataFrame) -> None:
    if data.empty:
        st.warning("Nenhum dado encontrado com os filtros aplicados.")
        return
    salario_medio = data["usd"].mean()
    salario_mediano = data["usd"].median()
    salario_maximo = data["usd"].max()
    total_registros = len(data)
    cargo_mais_frequente = data["cargo"].mode()[0]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("💵 Salário Médio", f"${salario_medio:,.0f}")
    col2.metric("🎯 Salário Mediano", f"${salario_mediano:,.0f}")
    col3.metric("🏆 Salário Máximo", f"${salario_maximo:,.0f}")
    col4.metric("📊 Total de Registros", f"{total_registros:,}")
    col5.metric("👔 Cargo Mais Frequente", cargo_mais_frequente)


# ================================
# GRÁFICOS
# ================================
def grafico_top_cargos(data: pd.DataFrame) -> None:
    contagem = data["cargo"].value_counts()
    elegiveis = contagem[contagem >= 30].index
    recorte = data[data["cargo"].isin(elegiveis)]
    if recorte.empty:
        st.info("Amostra insuficiente para ranquear cargos com os filtros atuais.")
        return
    top_cargos = (
        recorte.groupby("cargo")["usd"].mean().nlargest(10).sort_values().reset_index()
    )
    fig = px.bar(
        top_cargos,
        x="usd",
        y="cargo",
        orientation="h",
        title="Top 10 Cargos por Salário Médio (mín. 30 registros)",
        labels={"usd": "Média Salarial (USD)", "cargo": ""},
        color="usd",
        color_continuous_scale="Viridis",
    )
    fig.update_layout(title_x=0.5)
    st.plotly_chart(fig, use_container_width=True)


def grafico_distribuicao(data: pd.DataFrame) -> None:
    fig = px.histogram(
        data,
        x="usd",
        nbins=30,
        title="Distribuição de Salários Anuais",
        labels={"usd": "Faixa Salarial (USD)"},
        color_discrete_sequence=["#1f77b4"],
    )
    fig.update_layout(title_x=0.5)
    st.plotly_chart(fig, use_container_width=True)


def grafico_trabalho_remoto(data: pd.DataFrame) -> None:
    remoto_contagem = data["remoto"].value_counts().reset_index()
    remoto_contagem.columns = ["tipo_trabalho", "quantidade"]
    fig = px.pie(
        remoto_contagem,
        names="tipo_trabalho",
        values="quantidade",
        title="Proporção dos Tipos de Trabalho",
        hole=0.5,
        color_discrete_sequence=px.colors.sequential.RdBu,
    )
    fig.update_traces(textinfo="percent+label")
    fig.update_layout(title_x=0.5)
    st.plotly_chart(fig, use_container_width=True)


def grafico_salario_por_pais(data: pd.DataFrame) -> None:
    df_ds = data[data["cargo"] == "Data Scientist"]
    if df_ds.empty:
        st.info("Nenhum Cientista de Dados nos filtros aplicados.")
        return
    media_ds_pais = df_ds.groupby("residencia_iso3")["usd"].mean().reset_index()
    fig = px.choropleth(
        media_ds_pais,
        locations="residencia_iso3",
        color="usd",
        color_continuous_scale="RdYlGn",
        title="Salário Médio de Cientista de Dados por País",
        labels={"usd": "Salário Médio (USD)", "residencia_iso3": "País"},
    )
    fig.update_layout(title_x=0.5)
    st.plotly_chart(fig, use_container_width=True)


# ================================
# APP
# ================================
fonte = "bruto"
try:
    df, fonte = carregar_dados()
except FileNotFoundError:
    st.error(f"Arquivo de dados não encontrado: {ARQUIVO_DADOS.name}")
    st.stop()

df_filtrado = aplicar_filtros(df)
exibir_origem(fonte, carregar_relatorio_qualidade())

st.title("🎲 Dashboard de Análise de Salários na Área de Dados")
st.markdown(
    "Explore os dados salariais na área de dados nos últimos anos. "
    "Use os filtros à esquerda para refinar sua análise."
)

exibir_metricas(df_filtrado)
st.markdown("---")

if not df_filtrado.empty:
    col1, col2 = st.columns(2)
    with col1:
        grafico_top_cargos(df_filtrado)
    with col2:
        grafico_distribuicao(df_filtrado)
    col3, col4 = st.columns(2)
    with col3:
        grafico_trabalho_remoto(df_filtrado)
    with col4:
        grafico_salario_por_pais(df_filtrado)
else:
    st.warning("Ajuste os filtros para visualizar os gráficos.")

st.subheader("📄 Dados Detalhados")
st.dataframe(df_filtrado, use_container_width=True)
