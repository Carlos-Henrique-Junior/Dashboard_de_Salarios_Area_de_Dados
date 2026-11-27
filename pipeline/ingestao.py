"""Leitura do arquivo bruto e escrita da camada Silver."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .contrato import COLUNAS, verificar_colunas

TIPOS = {
    "ano": "Int16",
    "senioridade": "string",
    "contrato": "string",
    "cargo": "string",
    "salario": "Float64",
    "moeda": "string",
    "usd": "Float64",
    "residencia": "string",
    "remoto": "string",
    "empresa": "string",
    "tamanho_empresa": "string",
    "residencia_iso3": "string",
}

COLUNAS_TEXTO = [c for c, t in TIPOS.items() if t == "string"]


def ler_bruto(caminho: str | Path) -> pd.DataFrame:
    """Lê o CSV do curso (header em português) já no tipo declarado no contrato."""
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(f"arquivo bruto não encontrado: {caminho}")

    df = pd.read_csv(caminho, dtype=TIPOS, encoding="utf-8-sig")
    verificar_colunas(df)

    for coluna in COLUNAS_TEXTO:
        df[coluna] = df[coluna].str.strip()
    return df[COLUNAS]
