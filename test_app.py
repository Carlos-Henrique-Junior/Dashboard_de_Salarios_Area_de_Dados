import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ARQUIVO_DADOS = "dados-imersao-final.csv"
COLUNAS_ESPERADAS = {
    "ano",
    "senioridade",
    "contrato",
    "cargo",
    "usd",
    "remoto",
    "residencia_iso3",
    "tamanho_empresa",
}


@pytest.fixture
def app():
    at = AppTest.from_file("app.py", default_timeout=300)
    at.run()
    return at


def metricas_por_rotulo(at):
    return {metrica.label: metrica.value for metrica in at.metric}


def test_app_executa_sem_excecao(app):
    assert not app.exception
    assert app.title[0].value == "🎲 Dashboard de Análise de Salários na Área de Dados"
    rotulos = metricas_por_rotulo(app)
    for esperado in ["💵 Salário Médio", "🎯 Salário Mediano", "📊 Total de Registros"]:
        assert esperado in rotulos


def test_contrato_de_dados_do_csv():
    df = pd.read_csv(ARQUIVO_DADOS)
    assert not df.empty
    assert COLUNAS_ESPERADAS.issubset(df.columns)
    for coluna in ["ano", "senioridade", "contrato", "tamanho_empresa"]:
        assert df[coluna].notna().all(), f"Coluna {coluna} contém valores nulos"


def test_dashboard_nao_exibe_duplicatas_exatas(app):
    bruto = pd.read_csv(ARQUIVO_DADOS)
    unicas = bruto.drop_duplicates()

    total = metricas_por_rotulo(app)["📊 Total de Registros"]
    exibido = int(total.replace(",", ""))
    assert exibido < len(bruto), "o dashboard não aplicou o dedupe"
    assert exibido <= len(unicas)


def test_filtro_ano_restringe_dados(app):
    seletor_ano = app.sidebar.multiselect[0]
    seletor_ano.set_value([2025])
    app.run()

    assert not app.exception
    resultado = app.dataframe[0].value
    assert set(resultado["ano"].unique()) == {2025}
    total = metricas_por_rotulo(app)["📊 Total de Registros"]
    assert int(total.replace(",", "")) == len(resultado)


def test_mediana_nao_supera_a_media_na_distribuicao_atual(app):
    rotulos = metricas_por_rotulo(app)
    media = float(rotulos["💵 Salário Médio"].replace("$", "").replace(",", ""))
    mediana = float(rotulos["🎯 Salário Mediano"].replace("$", "").replace(",", ""))
    assert mediana <= media
