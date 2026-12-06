# Parte 2 — Projeto lógico NoSQL (MongoDB)

Este texto documenta a pesquisa, o mapeamento das 16 tabelas do script `universidade`
para o MongoDB e como cada restrição do esquema relacional foi garantida. O código do
mapeamento está em `esquema.py`.

## 1. Pesquisa: SGBDs NoSQL e suas representações

| Tipo | Como os dados são representados | Exemplos | Indicado para |
|---|---|---|---|
| Documentos | documentos (JSON/BSON) agrupados em coleções; cada documento pode ter listas e subdocumentos | MongoDB, CouchDB | objetos lidos inteiros, atributos multivalorados |
| Chave-valor | pares chave → valor, sem estrutura conhecida pelo banco | Redis, Amazon DynamoDB | cache, sessões, acesso só pela chave |
| Famílias de colunas | linhas identificadas por chave, com colunas agrupadas em famílias | Apache Cassandra, HBase | grande volume de escrita, consultas pela chave de partição |
| Grafos | nós e arestas, ambos com propriedades | Neo4j | dados em que os relacionamentos são o principal (redes, recomendações) |

Classificação baseada em Sadalage e Fowler (2012).

**SGBD escolhido:** o enunciado exige o MongoDB, um banco de documentos. Ele se encaixa
bem no esquema da disciplina:

- **Linhas viram documentos:** cada linha de uma tabela pode virar um documento com os mesmos campos.
- **Listas nativas:** atributos multivalorados, como `email` e `telefone` (arrays no PostgreSQL), viram listas.
- **Restrições:** a validação de esquema (`$jsonSchema`) e os índices únicos reproduzem boa parte das restrições do relacional.
- **Ambiente pronto:** o MongoDB já está instalado na EC2 da Atividade 2.

## 2. Métodos de mapeamento do relacional para documentos

O MongoDB oferece duas formas de representar um relacionamento (MongoDB, 2026a):

- **Referência:** o documento guarda a chave do outro, como uma chave estrangeira. É indicada
  quando o lado "muitos" é grande ou cresce sem limite e quando a entidade tem vida própria.
- **Embutimento:** o documento relacionado fica dentro do outro. É indicado para relações do
  tipo "contém" e para dados lidos e alterados juntos. Como uma gravação num único documento é
  atômica, o embutimento também evita operações em várias coleções.

Regras aplicadas neste trabalho:

1. Cada tabela de entidade vira uma coleção, cada linha vira um documento e as colunas viram
   campos com o mesmo nome.
2. Chave primária simples vira o `_id`. Chave primária composta vira um índice único composto,
   e o `_id` é gerado pelo MongoDB.
3. Chave estrangeira vira referência: o campo guarda o valor da chave do outro documento.
4. `leciona` (só as chaves) e `cursa` (chaves e nota) são associações que não existem fora da
   turma. Elas viraram listas dentro de `turmas`, o lado em que são lidas: as métricas da
   Parte 3 (alunos, médias, aprovados) são calculadas por turma.
5. Exceção: `alocacao` também é uma associação, mas ficou como coleção própria. O `UNIQUE
   (id_horario, id_sala)` vale entre turmas diferentes, e só um índice da coleção garante isso.

## 3. Mapeamento: 16 tabelas → 14 coleções

| Tabela | Coleção | Representação |
|---|---|---|
| usuario | `usuarios` | `_id` = cpf; email e telefone como listas |
| professor | `professores` | `_id` = mat_professor; `cpf` e `departamento` como referências |
| departamento | `departamentos` | `_id` = cod_depto; `chefe` como referência |
| curso | `cursos` | `_id` = idCurso (gerado pelo contador `cursos`) |
| estudante | `estudantes` | `_id` = mat_estudante; `cpf` como referência |
| vinculo | `vinculos` | `_id` = idVinculo (contador `vinculos`); `mat_estudante` e `curso` como referências |
| projeto | `projetos` | `_id` = id_projeto |
| plano | `planos` | índice único `pk_plano` (mat_estudante, ano) |
| disciplina | `disciplinas` | `_id` = cod_disc; `pre_req` e `depto_responsavel` como referências |
| semestre | `semestres` | índice único `pk_semestre` (ano, semestre) |
| sala, horario | `salas`, `horarios` | `_id` = id_sala, id_horario |
| turma | `turmas` | `_id` = id_turma; `cod_disc` e (ano, semestre) como referências |
| leciona | lista `turmas.professores` | matrículas dos professores da turma |
| cursa | lista `turmas.alunos` | `{mat_estudante, nota}` para cada aluno |
| alocacao | `alocacoes` | índices únicos `pk_alocacao` e `uq_alocacao` |

Coleção auxiliar: `contadores`, que faz o papel das sequências (`SERIAL`) do PostgreSQL.

## 4. Como cada restrição é garantida

### 4.1 Restrição de chave

- **Chave primária simples:** é o `_id`. O MongoDB cria sozinho um índice único nele.
- **Chave primária composta** (plano, semestre, alocacao): índice único composto.
- **UNIQUE** (`usuario.login`, `professor.cpf`, `estudante.cpf`, `uq_curso`, `uq_turma`,
  `uq_alocacao`): índice único. Quando alguma coluna aceita NULL, o índice é parcial
  (`partialFilterExpression` com `$type`): só entram os documentos com o campo preenchido. É o
  mesmo comportamento do `UNIQUE` do SQL, que não compara NULLs entre si (MongoDB, 2026c).
- **Chave de leciona dentro de turmas:** a lista `professores` tem `uniqueItems`, que impede
  repetir um professor na mesma turma.
- **Chave de cursa dentro de turmas:** um índice não impede itens repetidos dentro de um mesmo
  documento, então quem garante essa chave é o programa.

### 4.2 Restrição de domínio

| No PostgreSQL | No validador `$jsonSchema` |
|---|---|
| tipo da coluna | `bsonType` (string, int, double, date, array) |
| `VARCHAR(n)` e o domínio `matricula` (`VARCHAR(7)`) | `maxLength` |
| domínio `tipo_cpf` (`NUMERIC(13)`) | texto de até 13 dígitos (`pattern: ^[0-9]+$`) |
| tipos `ENUM` (jornada, formação, grau, turno, nível, status) | `enum` |
| `CHECK (orcamento > 0)` | `minimum: 0` + `exclusiveMinimum` |
| `CHECK (1 <= creditos AND creditos < 12)` | `minimum: 1`, `maximum: 12` + `exclusiveMaximum` |
| `MC DECIMAL(2)` | inteiro de -99 a 99 (o programa arredonda como o PostgreSQL) |
| colunas fixas da tabela | `additionalProperties: false` (o documento só tem os campos da tabela) |

Referência: MongoDB (2026b).

### 4.3 NOT NULL

O campo entra em `required` e o tipo não inclui `"null"` (ex.: `usuario.nome`,
`curso.turno`, `horario.dia`). Colunas que aceitam NULL incluem `"null"` no tipo.

### 4.4 Integridade referencial

O MongoDB não tem chave estrangeira. O programa faz esse papel de três formas:

1. **Antes de inserir ou alterar, confere a referência.** O programa recusa a operação se a
   referência não existir: `estudante.cpf` em `usuarios`, `vinculo.mat_estudante` em
   `estudantes` e `vinculo.curso` em `cursos`.
2. **Ao remover ou alterar uma chave, aplica a mesma ação do SQL:**

   | Operação | Ação no SQL | O que o programa faz |
   |---|---|---|
   | remover usuário | `ON DELETE SET NULL` em professor/estudante | `update_many(... {"$set": {"cpf": None}})` |
   | trocar o CPF de um usuário | `ON UPDATE CASCADE` | o `_id` não pode mudar, então o documento é recriado e as referências recebem o CPF novo |
   | remover estudante | `vinculo`: `SET NULL`; `cursa`: `CASCADE` | `$set` null nos vínculos e `$pull` nas listas de turmas |
   | remover estudante que tem plano | `SET NULL` em coluna da chave primária | recusado, como o PostgreSQL faz |
   | remover curso | `ON DELETE SET NULL` em vinculo | `update_many(... {"$set": {"curso": None}})` |

3. **Verifica o banco inteiro.** A opção "Verificar integridade referencial" usa `$lookup` para
   procurar referências quebradas nas 15 chaves estrangeiras do esquema.

### 4.5 Transações

Um MongoDB *standalone* (um único servidor, como o da EC2) não tem transações com vários
documentos (MongoDB, 2026d).

- **O que é atômico:** cada documento é gravado de forma atômica. Uma operação que mexe em várias
  coleções, como remover um estudante, acontece em passos.
- **Como o programa compensa:**
  - ordena os passos para não deixar referência quebrada;
  - desfaz à mão a troca de CPF se a nova inserção falhar;
  - a verificação de integridade detecta qualquer inconsistência.
- **Como ter transações:** seria preciso converter o MongoDB num *replica set*.

## 5. Outras diferenças em relação ao PostgreSQL

- **Sequências (`SERIAL`):** viraram a coleção `contadores`, atualizada com `$inc`. Como no
  PostgreSQL, um cadastro recusado "gasta" um número da sequência.
- **CPF:** é numérico no PostgreSQL e texto no MongoDB. Texto é o tipo natural de um
  identificador. A conversão é feita na integração da Parte 3.

## Referências

MONGODB. **Embedded data versus references**. [*S. l.*]: MongoDB, 2026a. Disponível em:
https://mongodb.com/docs/manual/data-modeling/concepts/embedding-vs-references/. Acesso em: 24 nov. 2026.

MONGODB. **Specify JSON schema validation**. [*S. l.*]: MongoDB, 2026b. Disponível em:
https://www.mongodb.com/docs/manual/core/schema-validation/specify-json-schema/. Acesso em: 24 nov. 2026.

MONGODB. **Partial indexes**. [*S. l.*]: MongoDB, 2026c. Disponível em:
https://mongodb.com/docs/manual/core/index-partial. Acesso em: 24 nov. 2026.

MONGODB. **Production considerations** (transactions). [*S. l.*]: MongoDB, 2026d. Disponível em:
https://www.mongodb.com/docs/manual/core/transactions-production-consideration/. Acesso em: 24 nov. 2026.

SADALAGE, P. J.; FOWLER, M. **NoSQL distilled**: a brief guide to the emerging world of
polyglot persistence. Upper Saddle River: Addison-Wesley, 2012.
