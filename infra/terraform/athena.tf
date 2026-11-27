resource "aws_athena_workgroup" "dashboard" {
  name        = "salarios-dashboard"
  description = "Consultas do dashboard de salários, com teto de bytes por query"

  configuration {
    enforce_workgroup_configuration    = true
    bytes_scanned_cutoff_per_query     = var.bytes_scanned_cutoff
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${aws_s3_bucket.lake.id}/athena-results/"

      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }
}
