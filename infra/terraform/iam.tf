# Papel de leitura para o dashboard/consultas.
# O trust abaixo aceita a conta inteira — é o ponto a estreitar quando existir um
# principal concreto (usuário, role de CI ou do serviço). Enquanto ninguém assumir,
# o papel não dá acesso a nada.

data "aws_iam_policy_document" "confianca_conta" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::${data.aws_caller_identity.atual.account_id}:root"]
    }
  }
}

data "aws_iam_policy_document" "leitura_silver" {
  statement {
    sid    = "LerSilverEBronze"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:GetObjectVersion",
    ]
    resources = [
      "${aws_s3_bucket.lake.arn}/${local.prefixos.silver}/*",
      "${aws_s3_bucket.lake.arn}/${local.prefixos.raw}/*",
    ]
  }

  statement {
    sid       = "ListarBucket"
    effect    = "Allow"
    actions   = ["s3:ListBucket", "s3:GetBucketLocation"]
    resources = [aws_s3_bucket.lake.arn]
  }

  statement {
    sid    = "LerCatalogo"
    effect = "Allow"
    actions = [
      "glue:GetDatabase",
      "glue:GetDatabases",
      "glue:GetTable",
      "glue:GetTables",
      "glue:GetPartition",
      "glue:GetPartitions",
    ]
    resources = [
      "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.atual.account_id}:catalog",
      "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.atual.account_id}:database/${aws_glue_catalog_database.mercado.name}",
      "arn:aws:glue:${var.aws_region}:${data.aws_caller_identity.atual.account_id}:table/${aws_glue_catalog_database.mercado.name}/*",
    ]
  }

  statement {
    sid    = "ConsultarNoWorkgroup"
    effect = "Allow"
    actions = [
      "athena:StartQueryExecution",
      "athena:GetQueryExecution",
      "athena:GetQueryResults",
      "athena:GetWorkGroup",
      "athena:StopQueryExecution",
    ]
    resources = [aws_athena_workgroup.dashboard.arn]
  }

  statement {
    sid    = "GravarResultadoEReler"
    effect = "Allow"
    actions = [
      "s3:PutObject",
      "s3:GetObject",
      "s3:ListMultipartUploadParts",
      "s3:AbortMultipartUpload",
    ]
    resources = ["${aws_s3_bucket.lake.arn}/athena-results/*"]
  }
}

resource "aws_iam_role" "leitor" {
  name               = "${var.projeto}-athena-leitor"
  description        = "Leitura da silver e execução de query no workgroup do dashboard"
  assume_role_policy = data.aws_iam_policy_document.confianca_conta.json
}

resource "aws_iam_role_policy" "leitor" {
  name   = "leitura-silver-e-athena"
  role   = aws_iam_role.leitor.id
  policy = data.aws_iam_policy_document.leitura_silver.json
}
