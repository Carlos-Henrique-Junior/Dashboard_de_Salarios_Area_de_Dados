variable "aws_region" {
  description = "Região do S3, do catálogo e do Athena. Precisa ser a mesma nos três."
  type        = string
  default     = "us-east-1"
}

variable "projeto" {
  description = "Prefixo dos recursos criados."
  type        = string
  default     = "salarios"
}

variable "bucket_name" {
  description = "Nome do bucket. Vazio = <projeto>-data-lake-<account_id>."
  type        = string
  default     = ""
}

variable "bytes_scanned_cutoff" {
  description = "Teto de bytes escaneados por query no Athena. 10485760 = 10 MB, o piso de cobrança."
  type        = number
  default     = 10485760
}

variable "enviar_csv" {
  description = "Envia dados-imersao-final.csv para raw/ no apply. false = use aws s3 cp."
  type        = bool
  default     = true
}

locals {
  bucket = var.bucket_name != "" ? var.bucket_name : "${var.projeto}-data-lake-${data.aws_caller_identity.atual.account_id}"
  prefixos = {
    raw    = "raw/mercado_dados"
    silver = "silver/mercado_dados"
  }
  tags = {
    Projeto    = var.projeto
    Camada     = "dados"
    Dono       = "Lemos Tech"
    Gerado_por = "terraform"
  }
}
