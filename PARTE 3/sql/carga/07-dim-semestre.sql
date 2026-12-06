WITH
pares AS (
  SELECT ano, semestre AS periodo FROM staging.pg_semestre
  UNION SELECT ano, semestre FROM staging.pg_turma
  UNION SELECT j ->> 'ano', j ->> 'semestre'
        FROM (SELECT json::jsonb AS j FROM staging.mongo_semestres) d
  UNION SELECT j ->> 'ano', j ->> 'semestre'
        FROM (SELECT json::jsonb AS j FROM staging.mongo_turmas) d
  UNION SELECT ano, periodo FROM staging.ufs_turmas
),
semestres AS (
  SELECT DISTINCT substring(trim(ano) from '^[0-9]+')::int AS ano,
                  substring(trim(periodo) from '^[0-9]+')::int AS periodo
  FROM pares
)
SELECT 0 AS sk_semestre, 0 AS ano, 0 AS periodo, 'N/I' AS descricao
UNION ALL
SELECT (ROW_NUMBER() OVER (ORDER BY ano, periodo))::int, ano, periodo,
       ano || '.' || periodo
FROM semestres
WHERE ano IS NOT NULL AND periodo IS NOT NULL
