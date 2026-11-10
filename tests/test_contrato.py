"""Testes do contrato de dados."""

from __future__ import annotations

import pandas as pd
import pytest
from conftest import montar

from pipeline.contrato import COLUNAS, ContratoInvalido, validar


def test_dataframe_valido_passa_sem_violacao(linha):
    relatorio = validar(montar([linha]))
    assert relatorio.total_invalidas == 0
    assert bool(relatorio.valido.all())
    assert relatorio.contagem_por_regra == {}


def test_coluna_ausente_e_erro_estrutural(linha):
    df = montar([linha]).drop(columns=["usd"])
    with pytest.raises(ContratoInvalido, match="ausentes"):
        validar(df)


def test_coluna_extra_e_erro_estrutural(linha):
    df = montar([linha])
    df["coluna_intrusa"] = "x"
    with pytest.raises(ContratoInvalido, match="fora do contrato"):
        validar(df)


@pytest.mark.parametrize(
    ("campo", "valor", "regra"),
    [
        ("contrato", "contrato", "contrato_fora_do_dominio"),
        ("remoto", "Home Office", "remoto_fora_do_dominio"),
        ("senioridade", "sênior", "senioridade_fora_do_dominio"),
        ("tamanho_empresa", "gigante", "tamanho_empresa_fora_do_dominio"),
        ("ano", 2019, "ano_fora_da_faixa"),
        ("usd", 0.0, "usd_invalido"),
        ("moeda", "US", "moeda_invalida"),
        ("residencia", "", "residencia_vazio"),
        ("residencia_iso3", "usa", "residencia_iso3_invalida"),
    ],
)
def test_cada_regra_e_identificada_pelo_nome(linha, campo, valor, regra):
    linha[campo] = valor
    relatorio = validar(montar([linha]))
    assert relatorio.total_invalidas == 1
    assert relatorio.motivos.iloc[0] == regra


def test_isolamento_do_motivo_por_linha(linha):
    ruim = {**linha, "contrato": "contrato"}
    relatorio = validar(montar([linha, ruim, linha]))
    assert relatorio.valido.tolist() == [True, False, True]
    assert relatorio.contagem_por_regra == {"contrato_fora_do_dominio": 1}


def test_iso3_nulo_e_aceito_quando_declarado_no_contrato(linha):
    linha["residencia_iso3"] = None
    relatorio = validar(montar([linha]))
    assert relatorio.total_invalidas == 0


def test_contrato_do_arquivo_real_e_o_declarado(csv_bruto):
    df = pd.read_csv(csv_bruto, dtype="string", encoding="utf-8-sig")
    assert list(df.columns) == COLUNAS
