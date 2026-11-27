# Infraestrutura AWS (Terraform)

Cria o mínimo para a camada Athena existir de verdade: bucket, catálogo com as
duas tabelas, workgroup com teto de bytes e um papel de leitura.

Não cria crawler — o schema vem do código (`catalog.tf`), que é o motivo de ele
ser revisável. O crawler continua sendo possível como descoberta pontual, mas o
schema publicado é o que está aqui.

## O que é criado

| Recurso | Para quê |
|---|---|
| `aws_s3_bucket` + versionamento, SSE-S3, bloqueio público, política TLS-only | armazenar raw, silver e resultado de query |
| `aws_glue_catalog_database` `db_mercado_dados` | metastore |
| `aws_glue_catalog_table` `bronze_mercado_dados` | CSV cru com schema declarado, `skip.header.line.count=1` |
| `aws_glue_catalog_table` `silver_mercado_dados` | parquet com **partição projetada** por `ano` (sem `MSCK REPAIR`) |
| `aws_athena_workgroup` `salarios-dashboard` | teto de bytes por query (10 MB), resultado criptografado e expirando em 7 dias |
| `aws_iam_role` `salarios-athena-leitor` | leitura da silver + execução no workgroup |
| `aws_s3_object` | envia o CSV para `raw/mercado_dados/` |

## Pré-requisitos (só você pode fazer)

1. Conta AWS com billing ativo — **exige cartão**, mesmo com custo de centavos.
2. Uma identidade com permissão para S3, Glue, Athena e IAM. Para uso pessoal,
   o caminho mais seguro é **AWS IAM Identity Center (SSO)** ou um usuário com
   permissões administrativas só durante a criação.
3. Credencial configurada **nesta máquina**, sem passar por chat:

```bash
aws configure sso --profile salarios     # recomendado
# ou
aws configure --profile salarios         # access key + secret
export AWS_PROFILE=salarios
aws sts get-caller-identity              # tem que responder o account id
```

O `aws` CLI está em `~/.local/bin/aws` (v2.40.0) e o Terraform em
`~/.local/bin/terraform` (v1.10.5). Nenhum dos dois tem credencial embutida.

## Aplicar

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # ajuste se quiser
terraform init
terraform plan            # confira: 14 recursos a criar, nenhum destroy
terraform apply
```

Depois do apply, a bronze já tem dado (o CSV foi enviado), mas a **silver está
vazia**: ela nasce do CTAS.

```bash
export WORKGROUP=salarios-dashboard
./aplicar_silver.sh
```

O script submete `../athena/02_silver_ctas.sql`, espera o estado e imprime a
contagem. O resultado esperado é **64.279** — o mesmo número que o pipeline
local produz a partir do mesmo CSV. Se divergir, a política de dedupe ou de
domínio saiu de sincronia entre os dois caminhos.

## Custo

| Recurso | Preço | Uso | Custo |
|---|---|---|---|
| S3 | $0,023/GB-mês | 10,2 MB + parquet | < $0,001/mês |
| Glue Data Catalog | 1M objetos/mês grátis | 2 tabelas | $0,00 |
| Athena | $5/TB, mínimo 10 MB/query | ~11 MB por query | ~$0,00005 |
| IAM, workgroup | sem custo | — | $0,00 |

Rodar tudo uma vez e consultar algumas centenas de vezes fica **abaixo de $0,05**.
O teto de 10 MB por query no workgroup é o que impede um laço acidental de
virar fatura.

## Destruir

O bucket tem `force_destroy = false`: destruir com objeto dentro falha de
propósito, para ninguém apagar dado por engano.

```bash
aws s3 rm "s3://$(terraform output -raw bucket)" --recursive
terraform destroy
```

## Decisão que ficou em aberto

O papel `salarios-athena-leitor` confia na conta inteira (`:root`). Isso é
aceitável enquanto ele não é assumido por ninguém, mas antes de usar em
produção o trust precisa apontar para o principal concreto — usuário, role de
CI ou role do serviço. Está comentado em `iam.tf`.
