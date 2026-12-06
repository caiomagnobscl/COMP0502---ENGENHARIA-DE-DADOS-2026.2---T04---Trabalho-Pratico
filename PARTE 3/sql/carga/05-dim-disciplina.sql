WITH
sigla AS (
  SELECT DISTINCT upper(trim(sigla)) AS codigo
  FROM staging.ufs_unidades
  WHERE NULLIF(trim(sigla), '') IS NOT NULL AND NULLIF(trim(nome), '') IS NOT NULL
),
sigla_academica AS (
  SELECT DISTINCT ON (upper(trim(sigla_academica)))
         upper(trim(sigla_academica)) AS sigla_academica,
         upper(trim(sigla))           AS codigo
  FROM staging.ufs_unidades
  WHERE NULLIF(trim(sigla_academica), '') IS NOT NULL AND NULLIF(trim(sigla), '') IS NOT NULL
  ORDER BY upper(trim(sigla_academica)), (trim(tipo_academica) = 'Departamento') DESC,
           length(id_unidade), id_unidade
),
nome_unidade AS (
  SELECT upper(trim(nome)) AS nome, min(upper(trim(sigla))) AS codigo
  FROM staging.ufs_unidades
  WHERE NULLIF(trim(sigla), '') IS NOT NULL AND NULLIF(trim(nome), '') IS NOT NULL
  GROUP BY upper(trim(nome))
  HAVING count(DISTINCT upper(trim(sigla))) = 1
),
ufs AS (
  SELECT DISTINCT ON (upper(trim(c.codigo)))
         upper(trim(c.codigo)) AS codigo,
         NULLIF(trim(c.nome), '') AS nome,
         left(COALESCE(s.codigo, sa.codigo, nu.codigo,
                       NULLIF(upper(trim(c.departamento)), '')), 100) AS departamento,
         substring(trim(c.cr_total) from '^[0-9]+')::int AS cr_total
  FROM staging.ufs_componentes c
  LEFT JOIN sigla s            ON s.codigo = upper(trim(c.departamento))
  LEFT JOIN sigla_academica sa ON sa.sigla_academica = upper(trim(c.departamento))
  LEFT JOIN nome_unidade nu    ON nu.nome = upper(trim(c.departamento))
  WHERE trim(c.nivel) = 'G' AND NULLIF(trim(c.codigo), '') IS NOT NULL
  ORDER BY upper(trim(c.codigo)), (lower(trim(c.ativo)) IN ('t', 'true', 's', 'sim', '1')) DESC,
           length(c.id_componente) DESC, c.id_componente DESC
),
pg AS (
  SELECT upper(trim(cod_disc)) AS codigo, NULLIF(trim(nome), '') AS nome,
         NULLIF(upper(trim(depto_responsavel)), '') AS departamento,
         substring(trim(creditos) from '^[0-9]+')::int AS cr_total
  FROM staging.pg_disciplina
),
mongo AS (
  SELECT upper(trim(j ->> '_id')) AS codigo, NULLIF(trim(j ->> 'nome'), '') AS nome,
         NULLIF(upper(trim(j ->> 'depto_responsavel')), '') AS departamento,
         substring(trim(j ->> 'creditos') from '^[0-9]+')::int AS cr_total
  FROM (SELECT json::jsonb AS j FROM staging.mongo_disciplinas) d
),
universidade AS (
  SELECT COALESCE(pg.codigo, mongo.codigo) AS codigo,
         COALESCE(pg.nome, mongo.nome) AS nome,
         COALESCE(pg.departamento, mongo.departamento) AS departamento,
         COALESCE(pg.cr_total, mongo.cr_total) AS cr_total
  FROM pg FULL JOIN mongo ON mongo.codigo = pg.codigo
),
todos AS (
  SELECT COALESCE(ufs.codigo, u.codigo) AS codigo,
         COALESCE(ufs.nome, u.nome, COALESCE(ufs.codigo, u.codigo)) AS nome,
         COALESCE(ufs.departamento, u.departamento) AS departamento_responsavel,
         COALESCE(ufs.cr_total, u.cr_total) AS cr_total,
         CASE WHEN ufs.codigo IS NULL THEN 'UNIVERSIDADE'
              WHEN u.codigo IS NULL THEN 'UFS'
              ELSE 'UFS+UNIVERSIDADE' END AS origem
  FROM ufs FULL JOIN universidade u ON u.codigo = ufs.codigo
)
SELECT 0 AS sk_disciplina, 'N/I' AS codigo, 'NÃO INFORMADO' AS nome,
       NULL::varchar AS departamento_responsavel, NULL::int AS cr_total,
       'NÃO INFORMADO' AS origem
UNION ALL
SELECT (ROW_NUMBER() OVER (ORDER BY codigo))::int, codigo, nome,
       departamento_responsavel, cr_total, origem
FROM todos
WHERE codigo IS NOT NULL
