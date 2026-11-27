# PRD — Dashboard de Salários na Área de Dados

**Versão:** 1.0 · **Data:** 24/11/2026 · **Autor:** Carlos Henrique Costa da Silva Junior
**Projeto no ar:** https://salarios.lemostech.dev.br

---

## 1. Problema

Discussão sobre salário na área de dados acontece quase sempre com número solto: "fulano ganha X", "júnior no Brasil tira Y". O dado que circula é anedótico, sem amostra declarada, e mistura moeda, senioridade e modelo de trabalho na mesma frase. Quem está entrando na área não consegue separar o que é padrão de mercado do que é caso isolado, e quem entrevista não consegue comparar uma proposta com a realidade.

Existe uma base pública de respostas de pesquisa salarial, com 133.339 linhas cobrindo 2020 a 2025. O problema é que ela chega crua: mais da metade das linhas é duplicata, há valores fora do domínio, e a distribuição é assimétrica o suficiente para a média mentir.

## 2. Para quem

**Primário — quem está migrando ou começando em dados no Brasil.** Quer saber se uma oferta é razoável para o seu nível, e não tem parâmetro.

**Secundário — quem entrevista ou contrata.** Precisa de referência para calibrar faixa salarial sem depender de recorte de consultoria paga.

**Terciário — o próprio autor, como peça de portfólio.** O projeto serve para demonstrar engenharia de dados de ponta a ponta: tratamento, publicação, consulta em SQL e entrega visual.

## 3. Objetivo

Responder quatro perguntas com número conferível e amostra declarada:

1. Senioridade e tamanho de empresa explicam a diferença salarial?
2. Qual o efeito de remoto, presencial e híbrido?
3. Quais cargos pagam mais, considerando apenas recortes com **mínimo de 30 registros**?
4. Como média e mediana evoluem ano a ano?

A mediana sempre ao lado da média: a distribuição é assimétrica, e média sozinha dá leitura otimista.

## 4. Fora de escopo

- Previsão salarial ou modelo de machine learning. O problema é descritivo.
- Dado de fora desta base: nenhuma raspagem, nenhuma integração com site de vaga.
- Cadastro de usuário, login ou painel administrativo. É consulta pública.
- Conversão para real. A base é em dólar e a conversão introduziria variação cambial no resultado.
- Atualização automática da fonte. A base é um recorte fechado de 2020 a 2025.

## 5. Escopo da versão 1

**Camada de dados.** Pipeline Bronze → Silver em Python: deduplicação exata, validação de contrato, quarentena de registro com domínio inválido e publicação em Parquet particionado por ano.

**Camada de consulta.** A mesma Silver consultável em SQL pelo Amazon Athena, com schema versionado no repositório.

**Camada de apresentação.** Dashboard em Streamlit, com filtro por senioridade, modelo de trabalho, porte de empresa e ano; média e mediana lado a lado; contagem de amostra visível em todo gráfico.

**Camada de infraestrutura.** Empacotamento em Docker, com o pipeline rodando dentro da imagem, e deploy automático a partir da branch `main`.

## 6. Requisitos funcionais

| ID | Requisito |
|---|---|
| RF01 | O pipeline deve remover duplicata exata e registrar quantas removeu |
| RF02 | O pipeline deve isolar em quarentena o registro fora do domínio, sem descartar silenciosamente |
| RF03 | O dashboard deve exibir contagem de amostra em todo recorte exibido |
| RF04 | Nenhum cargo é exibido como comparável com menos de 30 registros |
| RF05 | Média e mediana aparecem juntas, nunca uma sem a outra |
| RF06 | Todo gráfico é filtrável por ano, senioridade, modelo de trabalho e porte de empresa |

## 7. Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF01 | O dashboard carrega em menos de 3 segundos no recorte padrão |
| RNF02 | O pipeline é reprodutível: mesma entrada, mesma saída, mesma contagem |
| RNF03 | O resultado do tratamento é verificável por teste automatizado |
| RNF04 | Nenhuma credencial de nuvem é exigida para rodar localmente |

## 8. Critério de aceite

A versão 1 está concluída quando, partindo do CSV bruto, o pipeline produzir:

| Etapa | Linhas |
|---|---:|
| CSV bruto | 133.339 |
| Duplicatas exatas removidas | 68.722 |
| Registros únicos | 64.617 |
| Quarentena | 338 |
| **Silver publicada** | **64.279** |

com tamanho de 0,56 MiB, e o dashboard publicado responder às quatro perguntas do item 3 exibindo amostra em cada recorte. Qualquer divergência de contagem é falha, não diferença de arredondamento.

## 9. Riscos conhecidos

**Amostra pequena em cargos de nicho.** Resolvido por regra de produto: mínimo de 30 registros para exibir, e a contagem sempre visível.

**Média enganosa.** Mitigado exibindo mediana ao lado e declarando no texto que a distribuição é assimétrica.

**Paridade entre local e Athena não verificada.** O Terraform está escrito e validado, mas nada foi criado em nuvem; o número de 64.279 é o que o pipeline local produz. A primeira coisa a conferir num apply é se o Athena devolve a mesma contagem.

**Sem orquestração.** Não existe gatilho nem agendamento: o pipeline roda quando alguém manda. Para o recorte fechado da base isso é aceitável; para base que se atualiza, não seria.

## 10. Estado em 24/11/2026

Entregue: pipeline, testes, dashboard no ar, README de case, imagens e deploy automático.

Pendente: verificação de paridade com o Athena, que depende de conta AWS com billing ativo.

## Relações

[[projetos/INDEX]] · [[projetos/INVENTARIO-PROJETOS-HORAS]]
