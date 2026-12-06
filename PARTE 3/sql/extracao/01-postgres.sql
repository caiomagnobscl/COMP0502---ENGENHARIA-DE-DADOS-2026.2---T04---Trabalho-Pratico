
SELECT cpf::text AS cpf, nome::text AS nome
FROM universidade.usuario;

SELECT mat_professor::text AS mat_professor, cpf::text AS cpf,
       departamento::text AS departamento, formacao::text AS formacao,
       tipo_jornada_trabalho::text AS tipo_jornada_trabalho
FROM universidade.professor;

SELECT cod_depto::text AS cod_depto, nome::text AS nome
FROM universidade.departamento;

SELECT cod_disc::text AS cod_disc, nome::text AS nome, creditos::text AS creditos,
       depto_responsavel::text AS depto_responsavel
FROM universidade.disciplina;

SELECT ano::text AS ano, semestre::text AS semestre
FROM universidade.semestre;

SELECT id_turma::text AS id_turma, cod_disc::text AS cod_disc, numero::text AS numero,
       ano::text AS ano, semestre::text AS semestre
FROM universidade.turma;

SELECT id_turma::text AS id_turma, mat_professor::text AS mat_professor
FROM universidade.leciona;

SELECT id_turma::text AS id_turma, mat_estudante::text AS mat_estudante,
       nota::text AS nota
FROM universidade.cursa;
