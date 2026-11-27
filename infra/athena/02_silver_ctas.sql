-- Camada Silver: CTAS de CSV para Parquet, particionado por ano.
--
-- Mesma política do pipeline local (pipeline/tratamento.py):
--   1. dedupe exato nas 12 colunas;
--   2. quarentena de domínio inválido — aqui via WHERE, porque o CTAS aborta
--      em vez de gravar a linha ruim;
--   3. partição por ano, que é a coluna de filtro do dashboard.

DROP TABLE IF EXISTS db_mercado_dados.silver_mercado_dados;

CREATE TABLE db_mercado_dados.silver_mercado_dados
WITH (
  format = 'PARQUET',
  parquet_compression = 'SNAPPY',
  partitioned_by = ARRAY['ano'],
  external_location = 's3://SEU-BUCKET/silver/mercado_dados/'
) AS
SELECT DISTINCT
  senioridade,
  contrato,
  cargo,
  salario,
  moeda,
  usd,
  residencia,
  remoto,
  empresa,
  tamanho_empresa,
  residencia_iso3,
  ano
FROM db_mercado_dados.bronze_mercado_dados
WHERE senioridade     IN ('junior', 'pleno', 'senior', 'executivo')
  AND contrato        IN ('integral', 'parcial', 'freelancer')
  AND remoto          IN ('remoto', 'presencial', 'hibrido')
  AND tamanho_empresa IN ('pequena', 'media', 'grande')
  AND ano BETWEEN 2020 AND 2026
  AND usd > 0
  AND cargo IS NOT NULL
  AND TRIM(cargo) <> '';

-- Depois do CTAS, torne o schema da Silver explícito (O(1), não varre dado)
-- e confira a contagem contra o pipeline local.
MSCK REPAIR TABLE db_mercado_dados.silver_mercado_dados;
