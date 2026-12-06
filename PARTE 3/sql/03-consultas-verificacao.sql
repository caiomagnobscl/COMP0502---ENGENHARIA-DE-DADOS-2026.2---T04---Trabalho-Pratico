SELECT 'dim_departamento' AS tabela, count(*) FROM public.dim_departamento
UNION ALL SELECT 'dim_disciplina', count(*) FROM public.dim_disciplina
UNION ALL SELECT 'dim_professor',  count(*) FROM public.dim_professor
UNION ALL SELECT 'dim_semestre',   count(*) FROM public.dim_semestre
UNION ALL SELECT 'fato_turma',     count(*) FROM public.fato_turma;

SELECT origem, count(*) AS linhas, count(DISTINCT turma_origem) AS turmas,
       sum(qtd_matriculados) AS matriculas_somadas
FROM public.fato_turma
GROUP BY origem;

SELECT f.turma_origem AS turma, d.codigo AS disciplina, d.nome AS nome_disciplina,
       p.chave_origem AS matricula, p.nome AS professor, dep.codigo AS departamento,
       s.descricao AS semestre, f.qtd_matriculados, f.media_notas,
       f.qtd_aprovados, f.qtd_reprovados
FROM public.fato_turma f
JOIN public.dim_disciplina   d   ON d.sk_disciplina     = f.sk_disciplina
JOIN public.dim_professor    p   ON p.sk_professor      = f.sk_professor
JOIN public.dim_departamento dep ON dep.sk_departamento = f.sk_departamento
JOIN public.dim_semestre     s   ON s.sk_semestre       = f.sk_semestre
WHERE f.origem = 'UNIVERSIDADE'
ORDER BY f.turma_origem::int;

SELECT 'departamento' AS dimensao, codigo, nome FROM public.dim_departamento
WHERE origem = 'UFS+UNIVERSIDADE'
UNION ALL
SELECT 'disciplina', codigo, nome FROM public.dim_disciplina
WHERE origem = 'UFS+UNIVERSIDADE';

SELECT dep.nome AS departamento, s.descricao AS semestre,
       count(*) AS turmas, sum(t.qtd_matriculados) AS matriculados
FROM (SELECT DISTINCT origem, turma_origem, sk_departamento, sk_semestre, qtd_matriculados
      FROM public.fato_turma) t
JOIN public.dim_departamento dep ON dep.sk_departamento = t.sk_departamento
JOIN public.dim_semestre     s   ON s.sk_semestre       = t.sk_semestre
WHERE t.origem = 'UFS' AND dep.codigo = 'DCOMP'
GROUP BY dep.nome, s.ano, s.periodo, s.descricao
ORDER BY s.ano, s.periodo;

SELECT p.nome, p.tipo_jornada, p.formacao, count(*) AS turmas,
       sum(f.qtd_matriculados) AS alunos_atendidos
FROM public.fato_turma f
JOIN public.dim_professor    p   ON p.sk_professor      = f.sk_professor
JOIN public.dim_departamento dep ON dep.sk_departamento = f.sk_departamento
WHERE f.origem = 'UFS' AND dep.codigo = 'DCOMP'
GROUP BY p.nome, p.tipo_jornada, p.formacao
ORDER BY turmas DESC
LIMIT 15;

SELECT d.codigo, d.nome, sum(f.qtd_aprovados) AS aprovados,
       sum(f.qtd_reprovados) AS reprovados, round(avg(f.media_notas), 2) AS media
FROM (SELECT DISTINCT turma_origem, sk_disciplina, qtd_aprovados, qtd_reprovados, media_notas
      FROM public.fato_turma WHERE origem = 'UNIVERSIDADE') f
JOIN public.dim_disciplina d ON d.sk_disciplina = f.sk_disciplina
WHERE f.media_notas IS NOT NULL
GROUP BY d.codigo, d.nome
ORDER BY d.codigo;

SELECT table_schema, table_name, string_agg(privilege_type, ', ' ORDER BY privilege_type)
FROM information_schema.role_table_grants
WHERE grantee = 'etl'
GROUP BY table_schema, table_name
ORDER BY 1, 2;
