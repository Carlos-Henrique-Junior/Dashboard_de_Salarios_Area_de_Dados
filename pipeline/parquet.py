"""Escrita e leitura da Silver em parquet particionado por ano."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

PARTICAO = "ano"
SCHEMA_PARTICAO = pa.schema([(PARTICAO, pa.int16())])


def escrever(df: pd.DataFrame, destino: str | Path) -> dict[str, object]:
    """Grava um diretório hive (`ano=YYYY/`) e devolve o tamanho por partição."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)

    df.to_parquet(
        destino,
        partition_cols=[PARTICAO],
        index=False,
        compression="snappy",
        engine="pyarrow",
    )

    tamanhos = {}
    for pasta in sorted(destino.glob(f"{PARTICAO}=*")):
        total = sum(arquivo.stat().st_size for arquivo in pasta.rglob("*.parquet"))
        tamanhos[pasta.name.split("=", 1)[1]] = total

    return {
        "destino": str(destino),
        "bytes_total": int(sum(tamanhos.values())),
        "bytes_por_ano": tamanhos,
        "linhas": int(len(df)),
    }


def ler(destino: str | Path) -> pd.DataFrame:
    """Lê o dataset particionado de volta, com `ano` reconstruído como inteiro."""
    destino = Path(destino)
    if not destino.exists():
        raise FileNotFoundError(f"camada silver não encontrada: {destino}")

    conjunto = ds.dataset(
        destino,
        format="parquet",
        partitioning=ds.partitioning(SCHEMA_PARTICAO, flavor="hive"),
    )
    return conjunto.to_table().to_pandas()


def bytes_da_particao(destino: str | Path, ano: int) -> int:
    """Bytes físicos de uma partição — base do cálculo de bytes escaneados no Athena."""
    pasta = Path(destino) / f"{PARTICAO}={ano}"
    return sum(arquivo.stat().st_size for arquivo in pasta.rglob("*.parquet"))


__all__ = ["escrever", "ler", "bytes_da_particao"]
