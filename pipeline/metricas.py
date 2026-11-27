"""Agregados da Silver.

As mesmas perguntas que o Athena responde em SQL (`infra/athena/consultas.sql`).
Aqui em pandas para o dashboard funcionar sem credencial de nuvem.
"""

from __future__ import annotations

import pandas as pd


def por_senioridade_e_empresa(df: pd.DataFrame) -> pd.DataFrame:
    """Média, mediana e contagem por senioridade x tamanho de empresa."""
    agregado = (
        df.groupby(["senioridade", "tamanho_empresa"], observed=True)["usd"]
        .agg(media_usd="mean", mediana_usd="median", total_profissionais="count")
        .round(2)
        .reset_index()
        .sort_values("media_usd", ascending=False)
        .reset_index(drop=True)
    )
    return agregado


def por_ano(df: pd.DataFrame) -> pd.DataFrame:
    """Volume e média/mediana por ano de coleta."""
    return (
        df.groupby("ano", observed=True)["usd"]
        .agg(media_usd="mean", mediana_usd="median", total_profissionais="count")
        .round(2)
        .reset_index()
    )


def top_cargos(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Cargos com maior média, exigindo amostra mínima para não ranquear ruído."""
    contagem = df["cargo"].value_counts()
    elegiveis = contagem[contagem >= 30].index
    recorte = df[df["cargo"].isin(elegiveis)]
    if recorte.empty:
        return pd.DataFrame(columns=["cargo", "media_usd", "total_profissionais"])
    return (
        recorte.groupby("cargo", observed=True)["usd"]
        .agg(media_usd="mean", total_profissionais="count")
        .round(2)
        .reset_index()
        .nlargest(n, "media_usd")
        .reset_index(drop=True)
    )
