"""Fixtures compartilhadas dos testes do pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pipeline.ingestao import TIPOS  # noqa: E402

CSV_BRUTO = RAIZ / "dados-imersao-final.csv"

LINHA_PADRAO = {
    "ano": 2025,
    "senioridade": "senior",
    "contrato": "integral",
    "cargo": "Data Scientist",
    "salario": 150000.0,
    "moeda": "USD",
    "usd": 150000.0,
    "residencia": "US",
    "remoto": "remoto",
    "empresa": "US",
    "tamanho_empresa": "media",
    "residencia_iso3": "USA",
}


def montar(linhas: list[dict]) -> pd.DataFrame:
    """DataFrame com os mesmos dtypes que a ingestão produz."""
    base = [{**LINHA_PADRAO, **item} for item in linhas]
    return pd.DataFrame(base).astype(TIPOS)


@pytest.fixture
def linha() -> dict:
    return dict(LINHA_PADRAO)


@pytest.fixture(scope="session")
def csv_bruto() -> Path:
    if not CSV_BRUTO.exists():
        pytest.skip(f"arquivo bruto ausente: {CSV_BRUTO}")
    return CSV_BRUTO
