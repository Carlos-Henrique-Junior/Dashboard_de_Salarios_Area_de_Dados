"""Camada de tratamento: Bronze (CSV cru) -> Silver (parquet confiável).

Duas políticas explícitas:

1. duplicata exata é removida — o arquivo bruto foi concatenado com ele mesmo;
2. linha que viola o contrato vai para quarentena com o motivo, nunca é
   descartada em silêncio nem entra nos agregados.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .contrato import COLUNAS, RelatorioValidacao, validar


@dataclass
class ResultadoTratamento:
    silver: pd.DataFrame
    quarentena: pd.DataFrame
    validacao: RelatorioValidacao
    metricas: dict[str, object] = field(default_factory=dict)


def deduplicar(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Remove duplicata exata nas 12 colunas e devolve o antes/depois por ano."""
    antes_por_ano = df["ano"].value_counts().sort_index()
    unico = df.drop_duplicates(subset=COLUNAS, keep="first").reset_index(drop=True)
    depois_por_ano = unico["ano"].value_counts().sort_index()

    detalhe = {
        "linhas_brutas": int(len(df)),
        "linhas_unica": int(len(unico)),
        "duplicatas_removidas": int(len(df) - len(unico)),
        "duplicatas_por_ano": {
            str(ano): int(antes_por_ano.get(ano, 0) - depois_por_ano.get(ano, 0))
            for ano in antes_por_ano.index
        },
    }
    return unico, detalhe


def _estatistica(serie: pd.Series, funcao: str) -> float | None:
    """Estatística tolerante a recorte vazio (tudo na quarentena)."""
    if serie.empty:
        return None
    return round(float(getattr(serie, funcao)()), 2)


def processar(df_bruto: pd.DataFrame) -> ResultadoTratamento:
    """Aplica dedupe, valida o contrato e separa Silver de quarentena."""
    unico, dedupe = deduplicar(df_bruto)
    validacao = validar(unico)

    silver = unico.loc[validacao.valido].reset_index(drop=True)
    quarentena = unico.loc[~validacao.valido].copy()
    quarentena["motivo_quarentena"] = validacao.motivos.loc[~validacao.valido].values

    metricas: dict[str, object] = {
        **dedupe,
        "linhas_silver": int(len(silver)),
        "linhas_quarentena": int(len(quarentena)),
        "quarentena_por_motivo": validacao.contagem_por_regra,
        "media_usd_bruta": _estatistica(df_bruto["usd"], "mean"),
        "media_usd_silver": _estatistica(silver["usd"], "mean"),
        "mediana_usd_silver": _estatistica(silver["usd"], "median"),
    }
    return ResultadoTratamento(
        silver=silver, quarentena=quarentena, validacao=validacao, metricas=metricas
    )
