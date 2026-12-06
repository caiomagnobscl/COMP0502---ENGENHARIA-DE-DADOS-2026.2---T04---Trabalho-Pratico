

DROP SCHEMA IF EXISTS staging CASCADE;
DROP TABLE IF EXISTS public.fato_turma, public.dim_professor, public.dim_disciplina,
                     public.dim_departamento, public.dim_semestre CASCADE;


CREATE SCHEMA staging;

CREATE TABLE staging.pg_usuario      (cpf text, nome text);
CREATE TABLE staging.pg_professor    (mat_professor text, cpf text, departamento text,
                                      formacao text, tipo_jornada_trabalho text);
CREATE TABLE staging.pg_departamento (cod_depto text, nome text);
CREATE TABLE staging.pg_disciplina   (cod_disc text, nome text, creditos text,
                                      depto_responsavel text);
CREATE TABLE staging.pg_semestre     (ano text, semestre text);
CREATE TABLE staging.pg_turma        (id_turma text, cod_disc text, numero text,
                                      ano text, semestre text);
CREATE TABLE staging.pg_leciona      (id_turma text, mat_professor text);
CREATE TABLE staging.pg_cursa        (id_turma text, mat_estudante text, nota text);

CREATE TABLE staging.mongo_usuarios      (json text);
CREATE TABLE staging.mongo_professores   (json text);
CREATE TABLE staging.mongo_departamentos (json text);
CREATE TABLE staging.mongo_disciplinas   (json text);
CREATE TABLE staging.mongo_semestres     (json text);
CREATE TABLE staging.mongo_turmas        (json text);

CREATE TABLE staging.ufs_unidades (
  id_unidade text, nome text, sigla text, sigla_academica text,
  id_unidade_responsavel text, unidade_responsavel text, id_unidade_gestora text,
  unidade_gestora text, id_gestora_academica text, unidade_gestora_academica text,
  tipo_organizacional text, tipo_academica text
);
CREATE TABLE staging.ufs_componentes (
  id_componente text, nivel text, tipo_componente text, codigo text, nome text,
  departamento text, codigo_antigo text, ch_total text, cr_total text, ch_aula text,
  ch_laboratorio text, ch_estagio text, ch_dedicada_docente text, ch_ead text,
  equivalencia text, pre_requisito text, co_requisito text, ementa text,
  bibliografia text, curso text, ativo text, num_unidades text, tem_orientador text,
  aceita_subturma text, permite_horario_flexivel text,
  permite_horario_docente_flexivel text, conteudo_variavel text,
  eminentemente_pratica text
);
CREATE TABLE staging.ufs_docentes (
  siape text, nome text, tipo_jornada_trabalho text, formacao text, vinculo text,
  categoria text, classe_funcional text, lotacao text, data_admissao text
);
CREATE TABLE staging.ufs_turmas (
  componente_curricular text, codigo_componente text, codigo_turma text,
  campus_turma text, local text, ano text, periodo text, data_inicio text,
  data_fim text, docentes text, descricao_horario text, total_solicitacoes text,
  capacidade_aluno text, matriculados text, tipo text, data_consolidacao text,
  situacao_turma text, modalidade_educacao text
);

CREATE TABLE public.dim_departamento (
  sk_departamento integer      PRIMARY KEY,
  codigo          varchar(100) NOT NULL UNIQUE,  
  nome            varchar(300) NOT NULL,
  origem          varchar(30)  NOT NULL         
);

CREATE TABLE public.dim_disciplina (
  sk_disciplina            integer      PRIMARY KEY,
  codigo                   varchar(50)  NOT NULL UNIQUE,  
  nome                     varchar(300) NOT NULL,
  departamento_responsavel varchar(100),               
  cr_total                 integer,                    
  origem                   varchar(30)  NOT NULL          
);

CREATE TABLE public.dim_professor (
  sk_professor         integer      PRIMARY KEY,
  origem               varchar(30)  NOT NULL,   
  chave_origem         varchar(300) NOT NULL,   
  nome                 varchar(300) NOT NULL,
  tipo_jornada         varchar(30),             
  formacao             varchar(30),          
  departamento_lotacao varchar(300),
  CONSTRAINT uq_dim_professor UNIQUE (origem, chave_origem)
);

CREATE TABLE public.dim_semestre (
  sk_semestre integer     PRIMARY KEY,
  ano         smallint    NOT NULL,
  periodo     smallint    NOT NULL,
  descricao   varchar(10) NOT NULL,   
  CONSTRAINT uq_dim_semestre UNIQUE (ano, periodo)
);

CREATE TABLE public.fato_turma (
  sk_professor     integer      NOT NULL REFERENCES public.dim_professor,
  sk_disciplina    integer      NOT NULL REFERENCES public.dim_disciplina,
  sk_departamento  integer      NOT NULL REFERENCES public.dim_departamento,
  sk_semestre      integer      NOT NULL REFERENCES public.dim_semestre,
  origem           varchar(30)  NOT NULL,   
  turma_origem     varchar(150) NOT NULL,   
  qtd_matriculados integer      NOT NULL,
  media_notas      numeric(4,2),         
  qtd_aprovados    integer,            
  qtd_reprovados   integer,               
  CONSTRAINT pk_fato_turma PRIMARY KEY (origem, turma_origem, sk_professor)
);

COMMENT ON TABLE public.fato_turma IS
  'Turmas de graduação: uma linha por turma e professor.';
COMMENT ON COLUMN public.fato_turma.media_notas IS
  'Média das notas da turma. Só existe para as turmas da universidade (Partes 1 e 2).';

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA staging, public TO etl;
GRANT SELECT, INSERT, TRUNCATE ON ALL TABLES IN SCHEMA staging TO etl;
GRANT SELECT, INSERT, TRUNCATE ON ALL TABLES IN SCHEMA public  TO etl;
