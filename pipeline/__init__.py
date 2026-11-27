"""Pipeline Bronze -> Silver do dashboard de salários.

Uso: `python -m pipeline` (ver README, seção Pipeline de dados).
"""

from __future__ import annotations

from .contrato import COLUNAS, ContratoInvalido, RelatorioValidacao, validar
from .ingestao import ler_bruto
from .tratamento import ResultadoTratamento, deduplicar, processar

__all__ = [
    "COLUNAS",
    "ContratoInvalido",
    "RelatorioValidacao",
    "ResultadoTratamento",
    "validar",
    "ler_bruto",
    "deduplicar",
    "processar",
]
