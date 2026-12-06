WITH
pg_usuario AS (
  SELECT ltrim(trim(cpf), '0') AS cpf, NULLIF(trim(nome), '') AS nome
  FROM staging.pg_usuario
),
mongo_usuario AS (
  SELECT ltrim(trim(j ->> '_id'), '0') AS cpf, NULLIF(trim(j ->> 'nome'), '') AS nome
  FROM (SELECT json::jsonb AS j FROM staging.mongo_usuarios) d
),
usuario AS (
  SELECT COALESCE(p.cpf, m.cpf) AS cpf, COALESCE(p.nome, m.nome) AS nome
  FROM pg_usuario p FULL JOIN mongo_usuario m ON m.cpf = p.cpf
),
pg_professor AS (
  SELECT upper(trim(mat_professor)) AS mat, ltrim(trim(cpf), '0') AS cpf,
         NULLIF(upper(trim(departamento)), '') AS departamento,
         NULLIF(trim(formacao), '') AS formacao,
         NULLIF(trim(tipo_jornada_trabalho), '') AS jornada
  FROM staging.pg_professor
),
mongo_professor AS (
  SELECT upper(trim(j ->> '_id')) AS mat, ltrim(trim(j ->> 'cpf'), '0') AS cpf,
         NULLIF(upper(trim(j ->> 'departamento')), '') AS departamento,
         NULLIF(trim(j ->> 'formacao'), '') AS formacao,
         NULLIF(trim(j ->> 'tipo_jornada_trabalho'), '') AS jornada
  FROM (SELECT json::jsonb AS j FROM staging.mongo_professores) d
),
professor AS (
  SELECT COALESCE(p.mat, m.mat) AS mat,
         COALESCE(NULLIF(p.cpf, ''), NULLIF(m.cpf, '')) AS cpf,
         COALESCE(p.departamento, m.departamento) AS departamento,
         COALESCE(p.formacao, m.formacao) AS formacao,
         COALESCE(p.jornada, m.jornada) AS jornada
  FROM pg_professor p FULL JOIN mongo_professor m ON m.mat = p.mat
),
nome_departamento AS (
  SELECT DISTINCT ON (codigo) codigo, nome
  FROM (
    SELECT upper(trim(sigla)) AS codigo, upper(trim(nome)) AS nome, 1 AS prioridade
    FROM staging.ufs_unidades
    WHERE NULLIF(trim(sigla), '') IS NOT NULL AND NULLIF(trim(nome), '') IS NOT NULL
    UNION ALL
    SELECT upper(trim(cod_depto)), upper(trim(nome)), 2 FROM staging.pg_departamento
    UNION ALL
    SELECT upper(trim(j ->> '_id')), upper(trim(j ->> 'nome')), 3
    FROM (SELECT json::jsonb AS j FROM staging.mongo_departamentos) d
  ) x
  WHERE nome IS NOT NULL
  ORDER BY codigo, prioridade
),
universidade AS (
  SELECT 'UNIVERSIDADE' AS origem, p.mat AS chave_origem,
         COALESCE(u.nome, 'SEM NOME (' || p.mat || ')') AS nome,
         p.jornada AS tipo_jornada, p.formacao,
         COALESCE(d.nome, p.departamento) AS departamento_lotacao
  FROM professor p
  LEFT JOIN usuario u ON u.cpf = p.cpf
  LEFT JOIN nome_departamento d ON d.codigo = p.departamento
  WHERE p.mat IS NOT NULL
),
docente AS (
  SELECT DISTINCT ON (nome)
         nome, tipo_jornada_trabalho, formacao, lotacao
  FROM (SELECT upper(regexp_replace(trim(nome), '\s+', ' ', 'g')) AS nome,
               upper(trim(tipo_jornada_trabalho)) AS tipo_jornada_trabalho,
               upper(trim(formacao)) AS formacao,
               NULLIF(upper(trim(lotacao)), '') AS lotacao,
               vinculo, siape
        FROM staging.ufs_docentes) x
  WHERE NULLIF(nome, '') IS NOT NULL
  ORDER BY nome, (trim(vinculo) = 'Ativo Permanente') DESC, siape
),
nomes_nas_turmas AS (
  SELECT DISTINCT upper(regexp_replace(trim(n), '\s+', ' ', 'g')) AS nome
  FROM staging.ufs_turmas t,
       LATERAL regexp_split_to_table(COALESCE(t.docentes, ''), ',') AS n
  WHERE NULLIF(trim(n), '') IS NOT NULL
),
ufs AS (
  SELECT 'UFS' AS origem, n.nome AS chave_origem, n.nome,
         CASE d.tipo_jornada_trabalho
              WHEN 'DEDICAÇÃO EXCLUSIVA' THEN 'DE'
              WHEN '40 HORAS SEMANAIS'   THEN '40h'
              WHEN '20 HORAS SEMANAIS'   THEN '20h'
              ELSE NULLIF(d.tipo_jornada_trabalho, '') END AS tipo_jornada,
         CASE d.formacao
              WHEN 'DOUTORADO'      THEN 'Doutorado'
              WHEN 'MESTRADO'       THEN 'Mestrado'
              WHEN 'ESPECIALIZAÇÃO' THEN 'Especialização'
              WHEN 'GRADUAÇÃO'      THEN 'Graduação'
              WHEN 'SEM TITULAÇÃO'  THEN 'Sem titulação'
              ELSE initcap(NULLIF(d.formacao, '')) END AS formacao,
         d.lotacao AS departamento_lotacao
  FROM (SELECT nome FROM docente UNION SELECT nome FROM nomes_nas_turmas) n
  LEFT JOIN docente d ON d.nome = n.nome
),
todos AS (
  SELECT * FROM universidade
  UNION ALL
  SELECT * FROM ufs
)
SELECT 0 AS sk_professor, 'NÃO INFORMADO' AS origem, 'NÃO INFORMADO' AS chave_origem,
       'NÃO INFORMADO' AS nome, NULL::varchar AS tipo_jornada, NULL::varchar AS formacao,
       NULL::varchar AS departamento_lotacao
UNION ALL
SELECT (ROW_NUMBER() OVER (ORDER BY (origem = 'UFS'), chave_origem))::int,
       origem, chave_origem, nome, tipo_jornada, formacao, departamento_lotacao
FROM todos
