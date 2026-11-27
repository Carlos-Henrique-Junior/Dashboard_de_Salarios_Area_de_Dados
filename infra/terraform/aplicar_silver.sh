#!/usr/bin/env bash
# Executa o CTAS que transforma a bronze (CSV) na silver (parquet particionado)
# e espera terminar. Sem credencial configurada, falha no primeiro comando.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKGROUP="${WORKGROUP:-salarios-dashboard}"
SQL="$AQUI/../athena/02_silver_ctas.sql"
SAIDA="$(mktemp)"

# O arquivo tem comentários e o MSCK no fim: o CTAS é o bloco CREATE TABLE.
sed -n '/^CREATE TABLE/,/;$/{/^MSCK/!p}' "$SQL" > "$SAIDA"

echo ">> submetendo CTAS no workgroup $WORKGROUP"
ID=$(aws athena start-query-execution \
  --work-group "$WORKGROUP" \
  --query-string "file://$SAIDA" \
  --query 'QueryExecutionId' --output text)

echo ">> execução $ID"
for _ in $(seq 1 60); do
  ESTADO=$(aws athena get-query-execution --query-execution-id "$ID" \
    --query 'QueryExecution.Status.State' --output text)
  echo "   $ESTADO"
  case "$ESTADO" in
    SUCCEEDED) break ;;
    FAILED|CANCELLED)
      aws athena get-query-execution --query-execution-id "$ID" \
        --query 'QueryExecution.Status.StateChangeReason' --output text
      exit 1 ;;
  esac
  sleep 5
done

echo ">> contagem na silver"
aws athena start-query-execution --work-group "$WORKGROUP" \
  --query-string 'SELECT COUNT(*) AS total FROM db_mercado_dados.silver_mercado_dados' \
  --query 'QueryExecutionId' --output text | xargs -I{} \
  aws athena get-query-results --query-execution-id {} \
  --query 'ResultSet.Rows[1].Data[0].VarCharValue' --output text
