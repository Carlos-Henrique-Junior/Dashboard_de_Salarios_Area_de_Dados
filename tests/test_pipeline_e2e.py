"""Teste ponta a ponta no arquivo bruto real.

A expectativa é calculada fora do pipeline, com pandas puro e domínios escritos
à mão, para que uma mudança de regra no código não passe despercebida.
"""

from __future__ import annotations

import pandas as pd
from conftest import montar

from pipeline import parquet
from pipeline.__main__ import executar
from pipeline.ingestao import ler_bruto
from pipeline.tratamento import processar

SENIORIDADES = {"junior", "pleno", "senior", "executivo"}
CONTRATOS = {"integral", "parcial", "freelancer"}
REMOTOS = {"remoto", "presencial", "hibrido"}
TAMANHOS = {"pequena", "media", "grande"}


def _expectativa(bruto: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    unico = bruto.drop_duplicates().reset_index(drop=True)
    valido = (
        unico["senioridade"].isin(SENIORIDADES)
        & unico["contrato"].isin(CONTRATOS)
        & unico["remoto"].isin(REMOTOS)
        & unico["tamanho_empresa"].isin(TAMANHOS)
        & unico["ano"].between(2020, 2026)
        & (unico["usd"] > 0)
        & (unico["cargo"].str.strip() != "")
    )
    return unico[valido].reset_index(drop=True), unico[~valido].reset_index(drop=True)


def test_dataset_real_tem_duplicatas_exatas(csv_bruto):
    bruto = pd.read_csv(csv_bruto, dtype="string", encoding="utf-8-sig")
    unico = bruto.drop_duplicates()

    assert len(bruto) == 133_339
    assert len(unico) == 64_617
    assert len(bruto) - len(unico) == 68_722


def test_silver_bate_com_expectativa_independente(csv_bruto):
    resultado = processar(ler_bruto(csv_bruto))
    esperado_valido, esperado_invalido = _expectativa(ler_bruto(csv_bruto))

    assert len(resultado.silver) == len(esperado_valido)
    assert len(resultado.quarentena) == len(esperado_invalido)
    assert round(float(resultado.silver["usd"].mean()), 2) == round(
        float(esperado_valido["usd"].mean()), 2
    )


def test_quarentena_real_e_dominada_por_contrato_invalido(csv_bruto):
    resultado = processar(ler_bruto(csv_bruto))
    motivos = dict(resultado.metricas["quarentena_por_motivo"])

    assert motivos == {"contrato_fora_do_dominio": len(resultado.quarentena)}
    assert resultado.quarentena["contrato"].unique().tolist() == ["contrato"]


def test_execucao_completa_grava_silver_menor_que_o_csv(csv_bruto, tmp_path):
    resumo = executar(
        bruto=csv_bruto,
        silver=tmp_path / "silver",
        quarentena=tmp_path / "quarentena",
        relatorio=tmp_path / "qualidade.json",
    )

    assert resumo["silver"]["bytes_total"] < resumo["bytes_bruto"] / 4
    assert (tmp_path / "qualidade.json").exists()
    assert (tmp_path / "quarentena" / "invalidos.parquet").exists()

    relido = parquet.ler(tmp_path / "silver")
    assert len(relido) == resumo["linhas_silver"]


def test_ano_fora_da_faixa_vai_para_quarentena(linha):
    linha["ano"] = 1999
    resultado = processar(montar([linha]))
    assert len(resultado.quarentena) == 1
    assert resultado.quarentena["motivo_quarentena"].iloc[0] == "ano_fora_da_faixa"
