# Parte 3 — Esquema estrela e integração de dados

Este texto documenta o esquema estrela das turmas de graduação, as fontes de dados, a
arquitetura da ETL no Apache Hop e as regras usadas para integrar as fontes.

## 1. O esquema estrela

```mermaid
erDiagram
    fato_turma }o--|| dim_professor : sk_professor
    fato_turma }o--|| dim_disciplina : sk_disciplina
    fato_turma }o--|| dim_departamento : sk_departamento
    fato_turma }o--|| dim_semestre : sk_semestre
    fato_turma {
        int sk_professor FK
        int sk_disciplina FK
        int sk_departamento FK
        int sk_semestre FK
        varchar origem
        varchar turma_origem
        int qtd_matriculados
        numeric media_notas
        int qtd_aprovados
        int qtd_reprovados
    }
    dim_professor {
        int sk_professor PK
        varchar origem
        varchar chave_origem
        varchar nome
        varchar tipo_jornada
        varchar formacao
        varchar departamento_lotacao
    }
    dim_disciplina {
        int sk_disciplina PK
        varchar codigo
        varchar nome
        varchar departamento_responsavel
        int cr_total
        varchar origem
    }
    dim_departamento {
        int sk_departamento PK
        varchar codigo
        varchar nome
        varchar origem
    }
    dim_semestre {
        int sk_semestre PK
        smallint ano
        smallint periodo
        varchar descricao
    }
```

O banco `dw` fica no mesmo servidor RDS das Partes 1 e 2. O script está em
[`sql/02-esquema-dw.sql`](sql/02-esquema-dw.sql).

### 1.1 Grão da tabela de fatos

**Uma linha por turma e professor.** O enunciado associa cada fato a um professor, e uma
turma pode ter mais de um professor (na UFS, até três). Por isso:

- uma turma com dois professores tem duas linhas;
- as métricas da turma se repetem nessas linhas;
- `turma_origem` identifica a turma, e `(origem, turma_origem, sk_professor)` é a chave primária.

Para somar matriculados sem contar a turma duas vezes, a consulta pega cada turma uma vez
só (`SELECT DISTINCT origem, turma_origem, ...`). Há um exemplo em
[`sql/03-consultas-verificacao.sql`](sql/03-consultas-verificacao.sql), consulta 5.

### 1.2 Dimensões

| Dimensão | Atributos pedidos | Chave natural | Observação |
|---|---|---|---|
| `dim_professor` | nome, tipo da jornada, formação, departamento de lotação | `(origem, chave_origem)` | matrícula na universidade, nome na UFS |
| `dim_disciplina` | código, nome, departamento responsável, cr_total | `codigo` | departamento responsável = sigla |
| `dim_departamento` | código (sigla), nome | `codigo` | |
| `dim_semestre` | ano, período | `(ano, periodo)` | `descricao` = "2024.1" |

- **Chaves substitutas** (`sk_...`): números gerados pela carga, sem significado fora do
  esquema estrela.
- **Membro 0 ("NÃO INFORMADO")** em todas as dimensões: é usado quando a fonte não tem o
  dado (turma sem professor, disciplina sem departamento). Assim, toda linha do fato aponta
  para uma linha das dimensões e nenhuma turma é perdida.
- **`origem`** mostra de onde veio o membro: `UFS`, `UNIVERSIDADE` ou `UFS+UNIVERSIDADE`
  (existe nas duas fontes e foi integrado).

### 1.3 Métricas

| Métrica | Universidade (Partes 1 e 2) | UFS (CSV) |
|---|---|---|
| `qtd_matriculados` | número de alunos em `cursa` | coluna `matriculados` |
| `media_notas` | média das notas, com 2 casas | NULL (o portal não publica notas) |
| `qtd_aprovados` | alunos com nota >= 5 | NULL |
| `qtd_reprovados` | alunos com nota < 5 | NULL |

"Quando disponível": se nenhum aluno da turma tem nota, as três últimas métricas ficam
NULL. Alunos sem nota contam em `qtd_matriculados`, mas não em aprovados nem em reprovados.

## 2. Fontes de dados

| Fonte | Onde está | O que é extraído |
|---|---|---|
| Relacional (Parte 1) | RDS, banco `postgres`, esquema `universidade` | usuario, professor, departamento, disciplina, semestre, turma, leciona, cursa |
| NoSQL (Parte 2) | MongoDB na EC2, banco `universidade` | usuarios, professores, departamentos, disciplinas, semestres, turmas (com `professores` e `alunos`) |
| Portal dados.ufs.br (grupo Ensino) | arquivos CSV na pasta `hop/dados` | Unidades Acadêmicas, Componentes Curriculares, Docentes, Turmas de 2020 a 2026 |

As duas primeiras fontes têm as linhas originais do script e as linhas que os programas de
CRUD das Partes 1 e 2 inseriram ou alteraram. A extração lê tudo o que está nelas no momento
da carga.

## 3. Arquitetura da ETL

```
 PostgreSQL (Parte 1) ──[01-extrair-postgres]──┐
 MongoDB (Parte 2) ─────[02-extrair-mongodb]───┼──► dw.staging ──[04..07]──► dimensões ──[08]──► fato_turma
 CSV dados.ufs.br ──────[03-extrair-csv-ufs]───┘                 (dw.public)
```

O workflow `carga-dw.hwf` executa, em ordem:

1. **Limpar esquema estrela:** `TRUNCATE` nas 5 tabelas. A carga é completa e pode ser
   repetida sem duplicar linhas.
2. **Extração (pipelines 01, 02, 03):** copiam as fontes para o esquema `staging` do banco
   `dw`, sem transformar. Tudo é gravado como texto, e cada documento do MongoDB é gravado
   inteiro, em JSON.
3. **Carga das dimensões (04 a 07)** e, por último, **do fato (08)**. O SQL do *Table input*
   de cada pipeline faz as conversões e a integração e gera as chaves substitutas. O
   *Table output* grava no esquema estrela.

**Por que há uma área de preparação (staging).** As três fontes estão em sistemas
diferentes (dois servidores e arquivos), e uma consulta SQL não junta tabelas de bancos
diferentes. Com as fontes copiadas para o mesmo banco, a integração vira um conjunto de
junções em SQL, que pode ser lido e testado. Gravar tudo como texto evita que um valor
inesperado num CSV pare a extração: as conversões são feitas depois, de forma controlada
(por exemplo, `substring(cr_total from '^[0-9]+')::int` vira NULL em vez de dar erro).

Esse arranjo, em que o banco de destino faz as transformações depois da carga, é chamado
de ELT. O Hop continua sendo quem extrai, move os dados e orquestra a ordem dos passos.

## 4. Regras de integração

### 4.1 Universidade: PostgreSQL + MongoDB

As duas bases têm as mesmas linhas originais, e cada uma tem as alterações do seu CRUD. A
regra é a mesma para todas as tabelas:

- **Entidades** (professor, usuário, departamento, disciplina, turma): união pelas chaves
  primárias. Para cada atributo vale o valor do PostgreSQL; se ele estiver vazio (ou a linha
  não existir lá), vale o do MongoDB.
- **Associações** (`leciona`, `cursa`): união dos pares das duas fontes, sem repetição.

Efeitos testados (com operações de CRUD simuladas nas duas fontes):

| Situação | Resultado |
|---|---|
| professor removido no PostgreSQL (CRUD da Parte 1) | volta pelo MongoDB, com as turmas dele |
| usuário do professor removido no PostgreSQL (`cpf` vira NULL) | o nome vem do usuário no MongoDB |
| usuário removido no MongoDB (CRUD da Parte 2) | o nome vem do PostgreSQL |
| professor, turma e notas novos no PostgreSQL | entram no esquema estrela |

O CPF é número no PostgreSQL e texto no MongoDB. Os dois são comparados como texto, sem
zeros à esquerda.

### 4.2 Universidade + UFS (dimensões conformadas)

| Dimensão | Como os membros são casados | Quem tem prioridade |
|---|---|---|
| departamento | pela sigla (`DCOMP`, `DMA`, `DFI`, `DECAT`, `DEL` existem nas duas fontes) | nome da UFS |
| disciplina | pelo código (ex.: `COMP0311`, `MAT0064`) | atributos da UFS; vazios são completados com os da universidade |
| semestre | por `(ano, período)` | — |
| professor | não são casados: não há identificador comum (a matrícula SIAPE é mascarada no portal) | — |

Outras regras para os dados da UFS:

- **Departamentos:** a dimensão tem todas as Unidades Acadêmicas, uma por sigla. O campo
  `departamento` dos Componentes é procurado em Unidades pela sigla, depois pela sigla
  acadêmica (ex.: `COMP` em vez de `DCOMP`) e depois pelo nome (só se o nome pertencer a uma
  única unidade). Valores que não são encontrados entram com `origem = COMPONENTES`.
- **Disciplinas:** só componentes de nível `G` (graduação). Se um código se repete, fica o
  ativo e, entre os ativos, o de maior `id_componente`.
- **Turmas:** só as de graduação, isto é, aquelas cujo componente está na dimensão como
  componente de graduação da UFS. Se o código da turma tem sufixo (ex.: `EDSAU0015.3`) e não
  existe exatamente nos Componentes, procura-se o código sem o sufixo (`EDSAU0015`). Turmas
  com situação `CANCELADA` ou `EXCLUIDA` não entram. Uma turma é identificada pelo código do
  componente, código da turma, ano, período e campus, porque o mesmo código de turma aparece
  em dois campi no mesmo período (164 casos nos arquivos de 2020 a 2026).
- **Professores da UFS:** a chave é o nome em maiúsculas, sem espaços repetidos. Entram os
  docentes do CSV e também os nomes do campo `docentes` das turmas (separados por vírgula),
  porque professores que saíram da UFS não estão no CSV de docentes. Esses professores ficam
  sem jornada, formação e lotação.
- **Domínios:** os valores da UFS são convertidos para os do esquema da universidade, para
  que as duas origens fiquem comparáveis:

  | UFS | Esquema estrela |
  |---|---|
  | DEDICAÇÃO EXCLUSIVA / 40 HORAS SEMANAIS / 20 HORAS SEMANAIS | DE / 40h / 20h |
  | DOUTORADO / MESTRADO / ESPECIALIZAÇÃO / GRADUAÇÃO | Doutorado / Mestrado / Especialização / Graduação |
  | SEM TITULAÇÃO | Sem titulação |

### 4.3 Limitações conhecidas

- Dois docentes da UFS com o mesmo nome viram um só professor, porque o nome é a única
  chave disponível.
- Turmas da UFS cujo componente não está no arquivo de Componentes não entram, porque não é
  possível saber se são de graduação.
- Só a universidade tem notas. Por isso média, aprovados e reprovados só existem para as
  turmas das Partes 1 e 2.

## 5. Usuário das rotinas de integração

O Hop usa o usuário `etl` ([`sql/01-usuario-etl.sql`](sql/01-usuario-etl.sql)), que tem só
as permissões necessárias:

| Onde | Permissões | O que ele não pode fazer (testado) |
|---|---|---|
| banco `postgres`, esquema `universidade` (fonte) | `SELECT` | alterar dados da fonte |
| banco `dw`, esquemas `staging` e `public` | `SELECT`, `INSERT`, `TRUNCATE` | criar, alterar ou apagar tabelas; `UPDATE` |
| MongoDB, banco `universidade` | papel `read` | gravar no MongoDB |

As tabelas são criadas pelo usuário administrador (`professor`). O `etl` só as povoa.

## Referências

APACHE SOFTWARE FOUNDATION. **Apache Hop user manual**. [*S. l.*]: Apache Software
Foundation, 2026. Disponível em: https://hop.apache.org/manual/latest/. Acesso em: 25 nov. 2026.

KIMBALL, R.; ROSS, M. **The data warehouse toolkit**: the definitive guide to dimensional
modeling. 3. ed. Indianapolis: Wiley, 2013.

UNIVERSIDADE FEDERAL DE SERGIPE. **Portal de dados abertos da UFS**: grupo Ensino. São
Cristóvão: UFS, 2026. Disponível em: https://dados.ufs.br/group/ensino. Acesso em: 25 nov. 2026.
