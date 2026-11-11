-- Camada Bronze: CSV cru no S3, schema declarado (não inferido por crawler).
--
-- A fonte de verdade do catálogo é o Terraform (infra/terraform/catalog.tf):
-- este arquivo é o caminho manual, para quando não se quer (ou não se pode)
-- aplicar a stack. Os dois precisam dizer a mesma coisa.
--
-- Por que DDL e não só o Glue Crawler: o crawler reescreve a tabela a cada
-- execução e o schema deixa de ser versionado. Ele continua útil como
-- descoberta — rode uma vez, confira contra este arquivo e commite a diferença.
--
-- Substitua SEU-BUCKET pelo nome do bucket. A região do bucket, do catálogo e
-- do Athena precisa ser a mesma.

CREATE DATABASE IF NOT EXISTS db_mercado_dados;

DROP TABLE IF EXISTS db_mercado_dados.bronze_mercado_dados;

CREATE EXTERNAL TABLE db_mercado_dados.bronze_mercado_dados (
  ano              INT,
  senioridade      STRING,
  contrato         STRING,
  cargo            STRING,
  salario          DOUBLE,
  moeda            STRING,
  usd              DOUBLE,
  residencia       STRING,
  remoto           STRING,
  empresa          STRING,
  tamanho_empresa  STRING,
  residencia_iso3  STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
  'separatorChar' = ',',
  'quoteChar'     = '"',
  'escapeChar'    = '\\'
)
STORED AS TEXTFILE
LOCATION 's3://SEU-BUCKET/raw/mercado_dados/'
TBLPROPERTIES (
  'skip.header.line.count' = '1',
  'areColumnsQuoted'       = 'false'
);
