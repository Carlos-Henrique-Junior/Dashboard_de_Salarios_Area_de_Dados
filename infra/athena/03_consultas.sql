-- Consultas do dashboard contra a Silver.
-- O filtro por `ano` é o que aciona o partition pruning: só as partições
-- pedidas são lidas do S3.

-- 1. Média e mediana por senioridade x tamanho de empresa (pergunta principal)
SELECT
  senioridade,
  tamanho_empresa,
  ROUND(AVG(usd), 2)                          AS media_usd,
  ROUND(APPROX_PERCENTILE(usd, 0.5), 2)       AS mediana_usd,
  COUNT(*)                                    AS total_profissionais
FROM db_mercado_dados.silver_mercado_dados
GROUP BY senioridade, tamanho_empresa
ORDER BY media_usd DESC;

-- 2. Recorte de um ano só (lê uma partição)
SELECT
  senioridade,
  ROUND(AVG(usd), 2) AS media_usd,
  COUNT(*)           AS total_profissionais
FROM db_mercado_dados.silver_mercado_dados
WHERE ano = 2025
GROUP BY senioridade
ORDER BY media_usd DESC;

-- 3. Top cargos com amostra mínima — evita ranquear ruído de 1 registro
SELECT
  cargo,
  ROUND(AVG(usd), 2) AS media_usd,
  COUNT(*)           AS total_profissionais
FROM db_mercado_dados.silver_mercado_dados
WHERE ano >= 2024
GROUP BY cargo
HAVING COUNT(*) >= 30
ORDER BY media_usd DESC
LIMIT 10;

-- 4. Sanidade: o total da Silver tem de bater com o pipeline local
--    (64.279 linhas com o CSV de referência).
SELECT COUNT(*) AS total_linhas FROM db_mercado_dados.silver_mercado_dados;
