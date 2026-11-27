resource "aws_glue_catalog_database" "mercado" {
  name        = "db_mercado_dados"
  description = "Salários do mercado de dados — bronze em CSV, silver em parquet"
}

# Bronze: o CSV cru, schema declarado em código.
# Declarar a tabela aqui é o que substitui o crawler: o schema fica versionado,
# revisável em PR e não é reescrito a cada execução.
resource "aws_glue_catalog_table" "bronze" {
  name          = "bronze_mercado_dados"
  database_name = aws_glue_catalog_database.mercado.name
  table_type    = "EXTERNAL_TABLE"
  description   = "CSV cru em raw/mercado_dados — schema fixo, sem inferência"

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.lake.id}/${local.prefixos.raw}/"
    input_format  = "org.apache.hadoop.mapred.TextInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.serde2.OpenCSVSerde"
      parameters = {
        separatorChar = ","
        quoteChar     = "\""
        escapeChar    = "\\"
      }
    }

    columns {
      name = "ano"
      type = "int"
    }
    columns {
      name = "senioridade"
      type = "string"
    }
    columns {
      name = "contrato"
      type = "string"
    }
    columns {
      name = "cargo"
      type = "string"
    }
    columns {
      name = "salario"
      type = "double"
    }
    columns {
      name = "moeda"
      type = "string"
    }
    columns {
      name = "usd"
      type = "double"
    }
    columns {
      name = "residencia"
      type = "string"
    }
    columns {
      name = "remoto"
      type = "string"
    }
    columns {
      name = "empresa"
      type = "string"
    }
    columns {
      name = "tamanho_empresa"
      type = "string"
    }
    columns {
      name = "residencia_iso3"
      type = "string"
    }
  }

  parameters = {
    "skip.header.line.count" = "1"
    "areColumnsQuoted"       = "false"
    "EXTERNAL"               = "TRUE"
  }
}

# Silver: parquet particionado por ano, com partição projetada.
# Sem projeção, seria preciso MSCK REPAIR (ou crawler) depois de cada escrita.
resource "aws_glue_catalog_table" "silver" {
  name          = "silver_mercado_dados"
  database_name = aws_glue_catalog_database.mercado.name
  table_type    = "EXTERNAL_TABLE"
  description   = "Parquet tratado em silver/mercado_dados, particionado por ano"

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.lake.id}/${local.prefixos.silver}/"
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
    }

    columns {
      name = "senioridade"
      type = "string"
    }
    columns {
      name = "contrato"
      type = "string"
    }
    columns {
      name = "cargo"
      type = "string"
    }
    columns {
      name = "salario"
      type = "double"
    }
    columns {
      name = "moeda"
      type = "string"
    }
    columns {
      name = "usd"
      type = "double"
    }
    columns {
      name = "residencia"
      type = "string"
    }
    columns {
      name = "remoto"
      type = "string"
    }
    columns {
      name = "empresa"
      type = "string"
    }
    columns {
      name = "tamanho_empresa"
      type = "string"
    }
    columns {
      name = "residencia_iso3"
      type = "string"
    }
  }

  partition_keys {
    name = "ano"
    type = "int"
  }

  parameters = {
    "projection.enabled"        = "true"
    "projection.ano.type"       = "integer"
    "projection.ano.range"      = "2020,2026"
    "storage.location.template" = "s3://${aws_s3_bucket.lake.id}/${local.prefixos.silver}/ano=$${ano}/"
  }
}
