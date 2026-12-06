WITH
ufs AS (
  SELECT DISTINCT ON (upper(trim(sigla)))
         upper(trim(sigla)) AS codigo,
         upper(trim(nome))  AS nome
  FROM staging.ufs_unidades
  WHERE NULLIF(trim(sigla), '') IS NOT NULL AND NULLIF(trim(nome), '') IS NOT NULL
  ORDER BY upper(trim(sigla)), (trim(tipo_academica) = 'Departamento') DESC,
           length(id_unidade), id_unidade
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
pg AS (
  SELECT upper(trim(cod_depto)) AS codigo, NULLIF(trim(nome), '') AS nome
  FROM staging.pg_departamento
),
mongo AS (
  SELECT upper(trim(j ->> '_id')) AS codigo, NULLIF(trim(j ->> 'nome'), '') AS nome
  FROM (SELECT json::jsonb AS j FROM staging.mongo_departamentos) d
),
universidade AS (
  SELECT COALESCE(pg.codigo, mongo.codigo) AS codigo,
         upper(COALESCE(pg.nome, mongo.nome)) AS nome
  FROM pg FULL JOIN mongo ON mongo.codigo = pg.codigo
),
dos_componentes AS (
  SELECT DISTINCT upper(trim(c.departamento)) AS codigo
  FROM staging.ufs_componentes c
  WHERE trim(c.nivel) = 'G' AND NULLIF(trim(c.departamento), '') IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM ufs WHERE ufs.codigo = upper(trim(c.departamento)))
    AND NOT EXISTS (SELECT 1 FROM sigla_academica s
                    WHERE s.sigla_academica = upper(trim(c.departamento)))
    AND NOT EXISTS (SELECT 1 FROM nome_unidade n WHERE n.nome = upper(trim(c.departamento)))
),
todos AS (
  SELECT ufs.codigo, ufs.nome,
         CASE WHEN u.codigo IS NULL THEN 'UFS' ELSE 'UFS+UNIVERSIDADE' END AS origem
  FROM ufs LEFT JOIN universidade u ON u.codigo = ufs.codigo
  UNION ALL
  SELECT u.codigo, COALESCE(u.nome, u.codigo), 'UNIVERSIDADE'
  FROM universidade u
  WHERE u.codigo IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM ufs WHERE ufs.codigo = u.codigo)
  UNION ALL
  SELECT left(c.codigo, 100), c.codigo, 'COMPONENTES'
  FROM dos_componentes c
  WHERE NOT EXISTS (SELECT 1 FROM universidade u WHERE u.codigo = c.codigo)
)
SELECT 0 AS sk_departamento, 'N/I' AS codigo, 'NÃO INFORMADO' AS nome,
       'NÃO INFORMADO' AS origem
UNION ALL
SELECT (ROW_NUMBER() OVER (ORDER BY codigo))::int, codigo, nome, origem
FROM todos
