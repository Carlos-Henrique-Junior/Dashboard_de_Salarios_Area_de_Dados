# Dashboard de Salários na Área de Dados & Pipeline Serverless AWS

[![CI](https://github.com/LEMOSTECHIT/Dashboard_de_Salarios_Area_de_Dados/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/LEMOSTECHIT/Dashboard_de_Salarios_Area_de_Dados/actions/workflows/ci.yml)

Análise da remuneração no mercado de dados (133 mil registros brutos, 2020–2025) com duas
camadas de engenharia: um **pipeline Bronze → Silver** que trata e publica os dados, e um
**dashboard Streamlit** que consome a camada tratada. A mesma Silver é consultável em SQL
pelo Amazon Athena, com o schema versionado no repositório.

O ponto do projeto não é o gráfico: é **o que acontece entre o CSV cru e o número na tela**.

**No ar:** <https://salarios.lemostech.dev.br> — build automático a partir de `main`, com o
pipeline rodando dentro da imagem.

```
dados-imersao-final.csv (Bronze, 10,2 MiB)
        │
        ▼
python -m pipeline          ──► dedupe · contrato · quarentena
        │
        ▼
data/silver/ano=YYYY/*.parquet (Silver, 0,56 MiB, 18x menor)
        │
        ├──► Streamlit (local, sem credencial de nuvem)
        └──► Amazon Athena (SQL serverless sobre o S3)
```

## Perguntas que o dashboard responde

1. Senioridade e tamanho de empresa explicam a diferença salarial?
2. Qual o efeito de remoto × presencial × híbrido?
3. Quais cargos pagam mais **com amostra confiável** (mínimo de 30 registros)?
4. Como a média e a mediana evoluem ano a ano?

A mediana aparece ao lado da média de propósito: a distribuição é assimétrica e a média
sozinha dá uma leitura otimista do mercado.

## Resultado do tratamento (números reais deste dataset)

| Etapa | Linhas |
|---|---:|
| CSV bruto | 133.339 |
| Duplicatas exatas removidas | 68.722 (51,5%) |
| Registros únicos | 64.617 |
| Quarentena (domínio inválido) | 338 |
| **Silver publicada** | **64.279** |

| Métrica | Antes (bruto) | Depois (Silver) |
|---|---:|---:|
| Média salarial (USD) | 157.619,08 | 151.496,19 |
| Mediana salarial (USD) | — | 139.000,00 |
| Tamanho em disco | 10,2 MiB | 0,56 MiB (591 kB) |

A média cai 3,9% só por remover duplicata. O motivo está na seção
[Qualidade dos dados](#qualidade-dos-dados-o-que-apareceu-no-caminho).

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m pipeline          # Bronze -> Silver + data/qualidade.json
streamlit run app.py        # dashboard
```

O pipeline imprime o resumo e grava:

- `data/silver/ano=YYYY/*.parquet` — camada tratada, particionada por ano;
- `data/quarentena/invalidos.parquet` — linhas rejeitadas **com o motivo**;
- `data/qualidade.json` — contagens, médias e agregados da execução.

O dashboard prefere a Silver e cai no CSV bruto se ela não existir, então funciona nos dois
estados. `data/` é gerado e não é versionado.

### Testes

```bash
pip install -r requirements-dev.txt
pytest        # 41 testes
ruff check .
```

Os testes cobrem o contrato de dados (coluna ausente, domínio inválido, cada regra pelo nome),
o dedupe (chave das 12 colunas, ordem preservada), o round-trip do parquet, os agregados e um
teste ponta a ponta que recalcula a expectativa **fora** do pipeline e compara com a saída —
se alguém afrouxar uma regra, o teste acusa.

## Pipeline na AWS

Nada de clique no console. A stack é Terraform em [`infra/terraform/`](infra/terraform): bucket
com bloqueio público/TLS-only/SSE-S3, as duas tabelas no Glue Catalog, workgroup com teto de
bytes por query e um papel de leitura com escopo fechado. `terraform validate` passa; **nenhuma
conta AWS foi usada ainda**, então nada foi aplicado.

| Passo | Caminho | O que faz |
|---|---|---|
| 1 | `terraform apply` | bucket, catálogo, workgroup, IAM |
| 2 | [`aplicar_silver.sh`](infra/terraform/aplicar_silver.sh) | CTAS de CSV para Parquet particionado, espera o estado e imprime a contagem |
| 3 | [`03_consultas.sql`](infra/athena/03_consultas.sql) | consultas do dashboard e sanidade de contagem |

O caminho manual, sem Terraform, continua em [`infra/athena/`](infra/athena) — os dois precisam
dizer a mesma coisa, e hoje dizem.

**Por que DDL em vez de só Glue Crawler:** o crawler reescreve a tabela a cada execução e o
schema deixa de ser versionado — o que quebra reprodução e revisão. Ele continua útil como
descoberta: rode uma vez, compare com o DDL e commite a diferença. Usar só o DDL também
elimina o custo do crawler.

**Workgroup do Athena:** configure limite de bytes escaneados por query e local de resultado
criptografado. Com um dashboard público, o limite é o que impede alguém de queimar o
orçamento rodando consulta.

## Custo real (e uma correção)

| Recurso | Preço | Uso deste projeto | Custo |
|---|---|---|---|
| S3 (armazenamento) | $0,023/GB-mês | 10,2 MB | < $0,001/mês |
| Glue Crawler | $0,44/DPU-hora (mín. 1 min) | 1 execução | ~$0,007 por execução |
| Athena | $5/TB escaneado, **mínimo 10 MB por query** | 11 MB por query | ~$0,00005 por query |
| Glue Data Catalog | 1M objetos e 1M requests/mês grátis | 2 tabelas | $0,00 |

Rodando o crawler uma vez e 300 consultas no mês, o total fica **abaixo de $0,05**.
O S3 cabe no free tier (5 GB por 12 meses); **o Glue Crawler e o Athena não têm free tier** —
são pagos por uso. Versões anteriores deste README diziam que tudo cabia no free tier, o que
estava errado.

**O que o Parquet realmente economiza aqui:** a query deixa de varrer 10,2 MB e passa a varrer
a partição do ano pedido (2025: ~260 kB) — 18x menos bytes. Só que o Athena cobra um piso de
10 MB por query, então **neste volume o custo em dólar não muda**: o ganho é latência e o
padrão correto de modelagem. Numa base 100x maior, o mesmo recorte sairia de ~1,07 GB
($0,005) para ~26 MB ($0,0001) por query, que é onde a decisão passa a valer dinheiro.

## Qualidade dos dados: o que apareceu no caminho

**1. O arquivo está duplicado.** Metade das linhas é duplicata exata, e o padrão é por ano:

| Ano | Bruto | Únicas | Duplicatas |
|---|---:|---:|---:|
| 2020 | 75 | 75 | 0 |
| 2021 | 216 | 212 | 4 |
| 2022 | 1.660 | 1.113 | 547 |
| 2023 | 8.521 | 4.536 | 3.985 |
| 2024 | 62.240 | 27.689 | 34.551 |
| 2025 | 60.627 | 30.992 | 29.635 |

A proporção por ano (≈50% a partir de 2023) sugere concatenação do arquivo com ele mesmo, não
respondentes distintos. Efeito prático: como a duplicação se concentra em 2024–2025, a média
sobe de $151,5 mil para $157,6 mil — 3,9% de viés em cima de quem lê o número sem tratar.

**2. 338 registros com `contrato = "contrato"`.** Um valor de enum que nunca existiu: parece
falha de mapeamento (`contract` em inglês virou `contrato` em vez de `freelancer`). Vão para a
quarentena em vez de contaminar o agrupamento.

**3. Distribuições implausíveis, não corrigidas.** `tamanho_empresa` é 97,1% `media` e
`remoto` tem apenas 0,24% de `hibrido` — proporções que não batem com nenhuma base real de
mercado. Não há como recuperar o valor original a partir do arquivo; ficam registradas como
limitação conhecida, e é o primeiro item a validar com a fonte.

**4. Dois registros sem `residencia_iso3`.** Aceitos no contrato como campo opcional; só
afetam o mapa.

## Decisões de engenharia

- **Dedupe exato, não fuzzy.** Sem identificador único, qualquer heurística de similaridade
  descartaria pessoas diferentes com o mesmo perfil. A chave é a linha inteira.
- **Quarentena em vez de descarte.** Linha rejeitada sai do agregado, mas continua auditável
  com o motivo (`motivo_quarentena`), que é o que permite corrigir a origem.
- **Silver local, Athena opcional.** Um dashboard público com credencial da AWS é um vetor de
  custo: qualquer visitante roda query. O app lê o parquet da própria imagem; o Athena existe
  como caminho SQL documentado e reexecutável.
- **Partição por `ano`.** É o filtro que o dashboard usa, então é a partição que reduz leitura.

## Estrutura

```
app.py                      dashboard Streamlit
pipeline/                   contrato · ingestão · tratamento · parquet · métricas · CLI
tests/                      contrato, dedupe, parquet, métricas, ponta a ponta
infra/terraform/            bucket, catálogo, workgroup e IAM
infra/athena/               DDL, CTAS e consultas (caminho manual)
Dockerfile                  build roda o pipeline; a imagem sobe com a Silver pronta
```

## O que ainda não existe

- **Nuvem não aplicada:** o Terraform está escrito e validado, mas exige conta AWS com billing
  ativo e credencial configurada — nada foi criado. Enquanto isso, o número de 64.279 é o que o
  pipeline local produz; a paridade com o Athena é a primeira coisa a conferir no apply.
- **Orquestração:** não há gatilho (EventBridge + Lambda) nem agendamento; tanto o pipeline
  local quanto o CTAS rodam quando alguém manda.

## Deploy

Build e execução no EasyPanel (`pessoal/salarios-dashboard`), a partir de `main`. O Dockerfile
roda `python -m pipeline` durante a build, então a imagem sobe com a Silver pronta — não existe
passo manual entre o merge e o dashboard servindo o dado tratado.

O CI (`.github/workflows/ci.yml`) roda `ruff check`, o pipeline e `pytest` em cada push para
`main`. O pipeline roda **antes** dos testes de propósito: o app prefere a Silver, e sem ela o
teste que exige o número tratado falharia em vez de passar silenciosamente.

**Deploy não é automático.** O webhook do GitHub aponta para o EasyPanel em `:3000`, que não é
alcançável de fora (entrega retorna 502) — o painel escuta na rede local e a URL registrada não
roteia. Expor o painel na internet para ganhar auto-deploy trocaria um clique por superfície de
ataque, já que a única credencial do hook é o token na URL. O deploy é disparado pelo painel,
e o merge em `main` não publica nada sozinho.

## Dados e licença

A base vem de material de imersão (FIAP + Alura) e o repositório de origem **não declara
licença**. Isso é uma decisão em aberto, não um detalhe: hoje o demo está público em
<https://salarios.lemostech.dev.br>, servindo esse CSV.

Se a origem não puder ser confirmada e atribuída — ou a base trocada por uma de licença
explícita — o caminho conservador é tirar o demo do ar. A camada de tratamento é independente
do arquivo: trocar o CSV e ajustar o contrato basta para usar outra fonte.
