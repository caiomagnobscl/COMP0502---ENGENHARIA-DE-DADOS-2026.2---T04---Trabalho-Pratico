WITH
pg_turma AS (
  SELECT substring(trim(id_turma) from '^[0-9]+')::int AS id,
         NULLIF(upper(trim(cod_disc)), '') AS cod_disc,
         substring(trim(ano) from '^[0-9]+')::int AS ano,
         substring(trim(semestre) from '^[0-9]+')::int AS semestre
  FROM staging.pg_turma
),
mongo_turma AS (
  SELECT substring(trim(j ->> '_id') from '^[0-9]+')::int AS id,
         NULLIF(upper(trim(j ->> 'cod_disc')), '') AS cod_disc,
         substring(trim(j ->> 'ano') from '^[0-9]+')::int AS ano,
         substring(trim(j ->> 'semestre') from '^[0-9]+')::int AS semestre,
         CASE WHEN jsonb_typeof(j -> 'professores') = 'array'
              THEN j -> 'professores' ELSE '[]'::jsonb END AS professores,
         CASE WHEN jsonb_typeof(j -> 'alunos') = 'array'
              THEN j -> 'alunos' ELSE '[]'::jsonb END AS alunos
  FROM (SELECT json::jsonb AS j FROM staging.mongo_turmas) d
),
turma AS (
  SELECT COALESCE(p.id, m.id) AS id,
         COALESCE(p.cod_disc, m.cod_disc) AS cod_disc,
         COALESCE(p.ano, m.ano) AS ano,
         COALESCE(p.semestre, m.semestre) AS semestre
  FROM pg_turma p FULL JOIN mongo_turma m ON m.id = p.id
  WHERE COALESCE(p.id, m.id) IS NOT NULL
),
leciona AS (
  SELECT substring(trim(id_turma) from '^[0-9]+')::int AS id,
         upper(trim(mat_professor)) AS mat
  FROM staging.pg_leciona
  UNION
  SELECT m.id, upper(trim(p.mat))
  FROM mongo_turma m, jsonb_array_elements_text(m.professores) AS p(mat)
  WHERE NULLIF(trim(p.mat), '') IS NOT NULL
),
pg_cursa AS (
  SELECT substring(trim(id_turma) from '^[0-9]+')::int AS id,
         upper(trim(mat_estudante)) AS mat,
         NULLIF(trim(nota), '')::numeric AS nota
  FROM staging.pg_cursa
),
mongo_cursa AS (
  SELECT m.id, upper(trim(a ->> 'mat_estudante')) AS mat,
         NULLIF(trim(a ->> 'nota'), '')::numeric AS nota
  FROM mongo_turma m, jsonb_array_elements(m.alunos) AS a
),
cursa AS (
  SELECT COALESCE(p.id, m.id) AS id, COALESCE(p.mat, m.mat) AS mat,
         COALESCE(p.nota, m.nota) AS nota
  FROM pg_cursa p FULL JOIN mongo_cursa m ON m.id = p.id AND m.mat = p.mat
),
metricas AS (
  SELECT t.id,
         COUNT(c.mat)::int AS qtd_matriculados,
         ROUND(AVG(c.nota), 2) AS media_notas,
         CASE WHEN COUNT(c.nota) > 0
              THEN (COUNT(*) FILTER (WHERE c.nota >= 5))::int END AS qtd_aprovados,
         CASE WHEN COUNT(c.nota) > 0
              THEN (COUNT(*) FILTER (WHERE c.nota < 5))::int END AS qtd_reprovados
  FROM turma t LEFT JOIN cursa c ON c.id = t.id
  GROUP BY t.id
),
fato_universidade AS (
  SELECT 'UNIVERSIDADE' AS origem, t.id::text AS turma_origem,
         COALESCE(p.sk_professor, 0) AS sk_professor,
         COALESCE(d.sk_disciplina, 0) AS sk_disciplina,
         COALESCE(dep.sk_departamento, 0) AS sk_departamento,
         COALESCE(s.sk_semestre, 0) AS sk_semestre,
         m.qtd_matriculados, m.media_notas, m.qtd_aprovados, m.qtd_reprovados
  FROM turma t
  JOIN metricas m ON m.id = t.id
  LEFT JOIN leciona l ON l.id = t.id
  LEFT JOIN public.dim_professor p
         ON p.origem = 'UNIVERSIDADE' AND p.chave_origem = l.mat
  LEFT JOIN public.dim_disciplina d ON d.codigo = t.cod_disc
  LEFT JOIN public.dim_departamento dep ON dep.codigo = d.departamento_responsavel
  LEFT JOIN public.dim_semestre s ON s.ano = t.ano AND s.periodo = t.semestre
),
turma_ufs AS (
  SELECT DISTINCT ON (cod, turma, ano, periodo, campus) *
  FROM (SELECT upper(trim(codigo_componente)) AS cod,
               upper(trim(codigo_turma)) AS turma,
               substring(trim(ano) from '^[0-9]+')::int AS ano,
               substring(trim(periodo) from '^[0-9]+')::int AS periodo,
               NULLIF(upper(trim(campus_turma)), '') AS campus,
               COALESCE(substring(trim(matriculados) from '^[0-9]+')::int, 0) AS matriculados,
               docentes,
               upper(COALESCE(trim(situacao_turma), '')) AS situacao
        FROM staging.ufs_turmas) x
  WHERE NULLIF(cod, '') IS NOT NULL
    AND situacao NOT IN ('CANCELADA', 'EXCLUIDA', 'EXCLUÍDA')
  ORDER BY cod, turma, ano, periodo, campus, matriculados DESC
),
turma_ufs_graduacao AS (
  SELECT t.*, COALESCE(d1.sk_disciplina, d2.sk_disciplina) AS sk_disciplina,
         COALESCE(d1.departamento_responsavel, d2.departamento_responsavel) AS departamento,
         ARRAY(SELECT upper(regexp_replace(trim(n), '\s+', ' ', 'g'))
               FROM regexp_split_to_table(COALESCE(t.docentes, ''), ',') AS n
               WHERE NULLIF(trim(n), '') IS NOT NULL) AS nomes
  FROM turma_ufs t
  LEFT JOIN public.dim_disciplina d1
         ON d1.codigo = t.cod AND d1.origem LIKE 'UFS%'
  LEFT JOIN public.dim_disciplina d2
         ON d1.sk_disciplina IS NULL AND d2.codigo = split_part(t.cod, '.', 1)
        AND d2.origem LIKE 'UFS%'
  WHERE COALESCE(d1.sk_disciplina, d2.sk_disciplina) IS NOT NULL
),
fato_ufs AS (
  SELECT 'UFS' AS origem,
         concat_ws('-', t.cod, t.turma, concat_ws('.', t.ano, t.periodo), t.campus)
           AS turma_origem,
         COALESCE(p.sk_professor, 0) AS sk_professor,
         t.sk_disciplina,
         COALESCE(dep.sk_departamento, 0) AS sk_departamento,
         COALESCE(s.sk_semestre, 0) AS sk_semestre,
         t.matriculados AS qtd_matriculados,
         NULL::numeric AS media_notas, NULL::int AS qtd_aprovados, NULL::int AS qtd_reprovados
  FROM turma_ufs_graduacao t
  LEFT JOIN LATERAL unnest(CASE WHEN cardinality(t.nomes) = 0 THEN ARRAY[NULL::text]
                                ELSE t.nomes END) AS n(nome) ON true
  LEFT JOIN public.dim_professor p ON p.origem = 'UFS' AND p.chave_origem = n.nome
  LEFT JOIN public.dim_departamento dep ON dep.codigo = t.departamento
  LEFT JOIN public.dim_semestre s ON s.ano = t.ano AND s.periodo = t.periodo
),
todos AS (
  SELECT * FROM fato_universidade
  UNION ALL
  SELECT * FROM fato_ufs
)
SELECT DISTINCT ON (origem, turma_origem, sk_professor)
       sk_professor, sk_disciplina, sk_departamento, sk_semestre,
       origem, turma_origem, qtd_matriculados, media_notas,
       qtd_aprovados, qtd_reprovados
FROM todos
ORDER BY origem, turma_origem, sk_professor
