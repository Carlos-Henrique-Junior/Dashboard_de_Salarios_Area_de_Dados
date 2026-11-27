"""Testes dos agregados que alimentam o dashboard."""

from __future__ import annotations

from conftest import montar

from pipeline import metricas


def test_media_e_mediana_por_senioridade_e_empresa(linha):
    df = montar(
        [
            {**linha, "usd": 100000.0},
            {**linha, "usd": 200000.0, "cargo": "Outro"},
            {**linha, "usd": 300000.0, "senioridade": "pleno"},
        ]
    )
    tabela = metricas.por_senioridade_e_empresa(df)

    senior = tabela[tabela["senioridade"] == "senior"].iloc[0]
    assert senior["media_usd"] == 150000.0
    assert senior["mediana_usd"] == 150000.0
    assert senior["total_profissionais"] == 2
    assert tabela["media_usd"].is_monotonic_decreasing


def test_por_ano_conta_linhas(linha):
    df = montar(
        [
            {**linha, "ano": 2024},
            {**linha, "ano": 2024, "usd": 1.0},
            {**linha, "ano": 2025},
        ]
    )
    tabela = metricas.por_ano(df).set_index("ano")

    assert tabela.loc[2024, "total_profissionais"] == 2
    assert tabela.loc[2025, "total_profissionais"] == 1


def test_top_cargos_ignora_amostra_pequena(linha):
    linhas = [{**linha, "cargo": "Raro", "usd": 900000.0}]
    linhas += [
        {**linha, "cargo": "Comum", "usd": 100000.0, "salario": float(i)}
        for i in range(30)
    ]
    tabela = metricas.top_cargos(montar(linhas))

    assert "Raro" not in tabela["cargo"].tolist()
    assert tabela["cargo"].tolist() == ["Comum"]


def test_top_cargos_vazio_quando_nada_elegivel(linha):
    tabela = metricas.top_cargos(montar([linha]))
    assert tabela.empty
