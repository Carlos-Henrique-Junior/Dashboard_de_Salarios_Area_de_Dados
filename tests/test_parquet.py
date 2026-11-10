"""Testes da escrita/leitura em parquet particionado."""

from __future__ import annotations

import pytest
from conftest import montar

from pipeline import parquet


def test_particao_por_ano_e_roundtrip(linha, tmp_path):
    df = montar(
        [
            {**linha, "ano": 2024, "cargo": "A"},
            {**linha, "ano": 2025, "cargo": "B"},
            {**linha, "ano": 2025, "cargo": "C"},
        ]
    )
    escrita = parquet.escrever(df, tmp_path / "silver")

    assert escrita["linhas"] == 3
    assert set(escrita["bytes_por_ano"]) == {"2024", "2025"}
    assert (tmp_path / "silver" / "ano=2024").is_dir()

    lido = parquet.ler(tmp_path / "silver")
    assert len(lido) == 3
    assert sorted(lido["cargo"].tolist()) == ["A", "B", "C"]


def test_ano_volta_como_inteiro(linha, tmp_path):
    parquet.escrever(montar([linha]), tmp_path / "silver")
    lido = parquet.ler(tmp_path / "silver")
    assert not any("ano=" in coluna for coluna in lido.columns)
    assert int(lido["ano"].iloc[0]) == 2025


def test_bytes_da_particao_isolado(linha, tmp_path):
    df = montar([{**linha, "ano": 2024}, {**linha, "ano": 2025, "cargo": "Outro"}])
    parquet.escrever(df, tmp_path / "silver")

    bytes_2024 = parquet.bytes_da_particao(tmp_path / "silver", 2024)
    assert bytes_2024 > 0
    assert bytes_2024 < sum(
        arquivo.stat().st_size for arquivo in (tmp_path / "silver").rglob("*.parquet")
    )


def test_leitura_de_diretorio_inexistente_falha(tmp_path):
    with pytest.raises(FileNotFoundError):
        parquet.ler(tmp_path / "nao-existe")
