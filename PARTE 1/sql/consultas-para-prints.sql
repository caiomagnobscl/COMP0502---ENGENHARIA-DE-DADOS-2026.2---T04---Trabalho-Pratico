SELECT table_name FROM information_schema.tables
 WHERE table_schema = 'universidade' AND table_type = 'BASE TABLE'
 ORDER BY table_name;

SELECT cpf, nome, data_nascimento, email, telefone, login
  FROM universidade.usuario ORDER BY nome;

SELECT mat_professor, cpf FROM universidade.professor WHERE mat_professor = 'P400';

SELECT p.mat_professor, u.nome, p.cpf, p.departamento, p.formacao,
       p.tipo_jornada_trabalho, p.salario
  FROM universidade.professor p
  LEFT JOIN universidade.usuario u ON u.cpf = p.cpf
 ORDER BY length(p.mat_professor), p.mat_professor;

SELECT * FROM universidade.leciona WHERE mat_professor = 'P100';         
SELECT cod_depto, chefe FROM universidade.departamento WHERE cod_depto = 'DCOMP'; 
SELECT * FROM universidade.plano WHERE mat_estudante IN ('E103', 'E109'); 

SELECT * FROM universidade.turma ORDER BY id_turma;
SELECT * FROM universidade.semestre ORDER BY ano, semestre;

SELECT * FROM universidade.leciona WHERE id_turma = 3;
SELECT * FROM universidade.cursa   WHERE id_turma = 3;

SELECT * FROM universidade.leciona ORDER BY id_turma, mat_professor;

INSERT INTO universidade.professor (mat_professor, departamento, tipo_jornada_trabalho)
VALUES ('P9999', 'DCOMP', '30h');                       
INSERT INTO universidade.professor (mat_professor, departamento)
VALUES ('P9999', 'XYZ');                                 
INSERT INTO universidade.turma (cod_disc, numero, ano, semestre)
VALUES ('COMP0311', 1, 2017, 2);                         
INSERT INTO universidade.usuario (cpf, nome) VALUES (11111111100, 'Repetido'); 