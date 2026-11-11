output "bucket" {
  description = "Bucket do data lake"
  value       = aws_s3_bucket.lake.id
}

output "database" {
  description = "Database do Glue Data Catalog"
  value       = aws_glue_catalog_database.mercado.name
}

output "workgroup" {
  description = "Workgroup do Athena com teto de bytes por query"
  value       = aws_athena_workgroup.dashboard.name
}

output "role_leitor_arn" {
  description = "Papel de leitura (restringir o trust antes de usar em produção)"
  value       = aws_iam_role.leitor.arn
}

output "proximo_passo" {
  description = "Como popular a silver depois do apply"
  value       = "WORKGROUP=${aws_athena_workgroup.dashboard.name} ./aplicar_silver.sh"
}
