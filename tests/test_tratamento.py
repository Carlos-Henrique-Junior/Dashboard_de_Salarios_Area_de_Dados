"""Testes da camada de tratamento (dedupe + quarentena)."""

from __future__ import annotations

from conftest import montar

from pipeline.tratamento import deduplicar, processar


def test_duplicata_exata_e_removida(linha):
    df = montar([linha, dict(linha), dict(linha), {**linha, "usd": 90000.0}])
    unico, detalhe = deduplicar(df)

    assert len(unico) == 2
    assert detalhe["duplicatas_removidas"] == 2
    assert detalhe["duplicatas_por_ano"] == {"2025": 2}


def test_dedupe_usa_as_doze_colunas_como_chave(linha):
    """Diferença na última coluna do contrato já basta para não ser duplicata."""
    df = montar([linha, {**linha, "residencia_iso3": "BRA"}, dict(linha)])
    unico, detalhe = deduplicar(df)

    assert len(unico) == 2
    assert detalhe["duplicatas_removidas"] == 1
    assert unico["residencia_iso3"].tolist() == ["USA", "BRA"]


def test_dedupe_preserva_ordem_original(linha):
    df = montar(
        [
            {**linha, "usd": 200000.0},
            {**linha, "usd": 100000.0},
            {**linha, "usd": 200000.0},
        ]
    )
    unico, _ = deduplicar(df)
    assert unico["usd"].tolist() == [200000.0, 100000.0]


def test_linha_que_difere_em_uma_coluna_nao_e_duplicata(linha):
    df = montar([linha, {**linha, "salario": 150001.0}])
    unico, detalhe = deduplicar(df)
    assert len(unico) == 2
    assert detalhe["duplicatas_removidas"] == 0


def test_invalido_vai_para_quarentena_com_motivo(linha):
    valido = dict(linha)
    invalido = {**linha, "contrato": "contrato", "cargo": "Outro"}
    resultado = processar(montar([valido, invalido]))

    assert len(resultado.silver) == 1
    assert len(resultado.quarentena) == 1
    assert resultado.quarentena["motivo_quarentena"].tolist() == [
        "contrato_fora_do_dominio"
    ]
    assert resultado.metricas["quarentena_por_motivo"] == {
        "contrato_fora_do_dominio": 1
    }


def test_silver_nao_contem_valor_fora_do_dominio(linha):
    linha["contrato"] = "contrato"
    resultado = processar(montar([linha]))
    assert resultado.silver.empty
    assert set(resultado.silver.get("contrato", [])) <= {
        "integral",
        "parcial",
        "freelancer",
    }


def test_silver_mais_quarentena_cobre_todas_as_linhas_unicas(linha):
    linhas = [linha, dict(linha), {**linha, "usd": -1.0}, {**linha, "ano": 2030}]
    resultado = processar(montar(linhas))
    unicas, _ = deduplicar(montar(linhas))

    assert len(resultado.silver) + len(resultado.quarentena) == len(unicas)


def test_metricas_comparam_antes_e_depois_do_dedupe(linha):
    caro = {**linha, "usd": 300000.0, "salario": 300000.0}
    barato = {**linha, "usd": 100000.0, "salario": 100000.0}
    # o caro aparece 3x: infla a média bruta, mas não deve inflar a silver
    resultado = processar(montar([caro, caro, caro, barato]))

    assert resultado.metricas["linhas_silver"] == 2
    assert resultado.metricas["media_usd_bruta"] == 250000.0
    assert resultado.metricas["media_usd_silver"] == 200000.0
    assert resultado.metricas["mediana_usd_silver"] == 200000.0
