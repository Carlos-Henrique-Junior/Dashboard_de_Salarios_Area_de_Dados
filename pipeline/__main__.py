"""Execução do pipeline: python -m pipeline"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import metricas, parquet
from .ingestao import ler_bruto
from .tratamento import processar

RAIZ = Path(__file__).resolve().parent.parent
BRUTO_PADRAO = RAIZ / "dados-imersao-final.csv"
SILVER_PADRAO = RAIZ / "data" / "silver"
QUARENTENA_PADRAO = RAIZ / "data" / "quarentena"
RELATORIO_PADRAO = RAIZ / "data" / "qualidade.json"


def executar(
    bruto: Path = BRUTO_PADRAO,
    silver: Path = SILVER_PADRAO,
    quarentena: Path = QUARENTENA_PADRAO,
    relatorio: Path = RELATORIO_PADRAO,
) -> dict[str, Any]:
    """Roda Bronze -> Silver e devolve o relatório de execução."""
    df_bruto = ler_bruto(bruto)
    resultado = processar(df_bruto)

    escrita = parquet.escrever(resultado.silver, silver)

    quarentena.mkdir(parents=True, exist_ok=True)
    arquivo_quarentena = quarentena / "invalidos.parquet"
    resultado.quarentena.to_parquet(arquivo_quarentena, index=False)

    resumo = {
        **resultado.metricas,
        "arquivo_bruto": str(bruto),
        "bytes_bruto": Path(bruto).stat().st_size,
        "silver": escrita,
        "quarentena": {
            "arquivo": str(arquivo_quarentena),
            "bytes": arquivo_quarentena.stat().st_size,
        },
        "agregados": {
            "por_ano": metricas.por_ano(resultado.silver).to_dict("records"),
            "top_cargos": metricas.top_cargos(resultado.silver).to_dict("records"),
        },
    }

    relatorio.parent.mkdir(parents=True, exist_ok=True)
    relatorio.write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    return resumo


def _formatar(resumo: dict[str, object]) -> str:
    silver = resumo["silver"]  # type: ignore[index]
    linhas = [
        "Bronze -> Silver",
        f"  linhas brutas      : {resumo['linhas_brutas']:,}",
        f"  duplicatas exatas  : {resumo['duplicatas_removidas']:,}",
        f"  quarentena         : {resumo['linhas_quarentena']:,}",
        f"  linhas silver      : {resumo['linhas_silver']:,}",
        f"  média USD bruta    : ${resumo['media_usd_bruta']:,.2f}",
        f"  média USD silver   : ${resumo['media_usd_silver']:,.2f}",
        f"  mediana USD silver : ${resumo['mediana_usd_silver']:,.2f}",
        f"  parquet total      : {silver['bytes_total']:,} bytes",
        f"  bruto (csv)        : {resumo['bytes_bruto']:,} bytes",
    ]
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Pipeline Bronze -> Silver dos salários"
    )
    parser.add_argument("--bruto", type=Path, default=BRUTO_PADRAO)
    parser.add_argument("--silver", type=Path, default=SILVER_PADRAO)
    parser.add_argument("--quarentena", type=Path, default=QUARENTENA_PADRAO)
    parser.add_argument("--relatorio", type=Path, default=RELATORIO_PADRAO)
    args = parser.parse_args(argv)

    resumo = executar(args.bruto, args.silver, args.quarentena, args.relatorio)
    print(_formatar(resumo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
