"""Contrato de dados da camada Silver.

Define o schema esperado, os domínios de cada coluna categórica e as regras que
uma linha precisa cumprir para ser publicada. Linha que falha não é descartada
em silêncio: vai para a quarentena com o motivo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

COLUNAS = [
    "ano",
    "senioridade",
    "contrato",
    "cargo",
    "salario",
    "moeda",
    "usd",
    "residencia",
    "remoto",
    "empresa",
    "tamanho_empresa",
    "residencia_iso3",
]

DOMINIOS: dict[str, set[str]] = {
    "senioridade": {"junior", "pleno", "senior", "executivo"},
    "contrato": {"integral", "parcial", "freelancer"},
    "remoto": {"remoto", "presencial", "hibrido"},
    "tamanho_empresa": {"pequena", "media", "grande"},
}

OBRIGATORIAS = [
    "ano",
    "senioridade",
    "contrato",
    "cargo",
    "salario",
    "moeda",
    "usd",
    "residencia",
    "remoto",
    "empresa",
    "tamanho_empresa",
]

ANO_MIN, ANO_MAX = 2020, 2026
ISO3 = re.compile(r"^[A-Z]{3}$")


class ContratoInvalido(Exception):
    """Erro estrutural: o arquivo não tem as colunas do contrato."""


@dataclass
class RelatorioValidacao:
    """Resultado da validação linha a linha."""

    valido: pd.Series
    motivos: pd.Series
    contagem_por_regra: dict[str, int] = field(default_factory=dict)

    @property
    def total_invalidas(self) -> int:
        return int((~self.valido).sum())


def verificar_colunas(df: pd.DataFrame) -> None:
    faltando = [c for c in COLUNAS if c not in df.columns]
    if faltando:
        raise ContratoInvalido(f"colunas ausentes no arquivo bruto: {faltando}")
    extras = [c for c in df.columns if c not in COLUNAS]
    if extras:
        raise ContratoInvalido(f"colunas fora do contrato: {extras}")


def _motivo_da_linha(df: pd.DataFrame) -> pd.Series:
    """Primeira regra violada por linha, na ordem em que o contrato a declara."""
    motivo = pd.Series(pd.NA, index=df.index, dtype="object")

    def marcar(condicao: pd.Series, regra: str) -> None:
        alvo = condicao.fillna(False) & motivo.isna()
        motivo.loc[alvo] = regra

    for coluna, dominio in DOMINIOS.items():
        marcar(~df[coluna].isin(dominio), f"{coluna}_fora_do_dominio")

    marcar(~df["ano"].between(ANO_MIN, ANO_MAX), "ano_fora_da_faixa")
    marcar(df["salario"].isna() | (df["salario"] <= 0), "salario_invalido")
    marcar(df["usd"].isna() | (df["usd"] <= 0), "usd_invalido")
    marcar(~df["moeda"].fillna("").str.fullmatch(ISO3), "moeda_invalida")

    for coluna in OBRIGATORIAS:
        if coluna in DOMINIOS or coluna == "ano":
            continue
        texto = df[coluna].astype("string").fillna("").str.strip()
        marcar(texto.eq(""), f"{coluna}_vazio")

    iso3 = df["residencia_iso3"].astype("string").fillna("").str.strip()
    marcar(iso3.ne("") & ~iso3.str.fullmatch(ISO3), "residencia_iso3_invalida")
    return motivo


def validar(df: pd.DataFrame) -> RelatorioValidacao:
    """Valida o DataFrame inteiro e devolve a máscara de linhas publicáveis."""
    verificar_colunas(df)
    motivos = _motivo_da_linha(df)
    valido = motivos.isna()
    contagem = motivos.dropna().value_counts().to_dict()
    return RelatorioValidacao(
        valido=valido,
        motivos=motivos,
        contagem_por_regra={str(k): int(v) for k, v in contagem.items()},
    )
