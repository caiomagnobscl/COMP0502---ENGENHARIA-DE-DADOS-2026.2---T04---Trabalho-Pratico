# Parte 1 — CRUD relacional (PostgreSQL no Amazon RDS)

Programa em Python que faz o CRUD (cadastrar, consultar, alterar e remover)
das tabelas `usuario`, `professor`, `turma` e `leciona` do esquema
`universidade`, no PostgreSQL do Amazon RDS. Depois de cada operação, o
programa mostra o efeito no banco, inclusive as ações em cascata
(`ON DELETE` / `ON UPDATE`).

## Estrutura

| Arquivo | O que faz |
|---|---|
| `main.py` | menu principal e resumo do banco (as 16 tabelas e a quantidade de linhas) |
| `bd.py` | conexão com o RDS, transações e tradução dos erros do PostgreSQL |
| `menus.py` | laço dos menus e tratamento dos erros |
| `entrada.py` | leitura do teclado e exibição de tabelas |
| `usuario.py`, `professor.py`, `turma.py`, `leciona.py` | o SQL de cada tabela e a tela correspondente |
| `sql/universidade-dump-corrigido.sql` | script do professor, com os ajustes descritos abaixo |
| `sql/consultas-para-prints.sql` | consultas para mostrar no pgAdmin o efeito de cada operação |

## Como executar

1. Instale o Python 3.13 ou mais novo.
2. Instale as bibliotecas: `py -m pip install -r requirements.txt`
3. Confira os dados do RDS no arquivo `.env`.
4. Rode `sql/universidade-dump-corrigido.sql` no banco (pgAdmin ou psql).
5. Execute: `py main.py`

## Ajustes no script do professor

Os ajustes não mudam o esquema nem os dados:

1. `DROP SCHEMA IF EXISTS`: o script original dá erro quando o esquema ainda não existe.
2. `setval` nas sequências: o script insere os ids na mão (turmas 1 a 27), mas a
   sequência `seq_turma` continuava em 1; a primeira turma cadastrada pelo
   programa daria `duplicate key value violates unique constraint "pk_turma"`.
3. `SET client_encoding = 'UTF8'`: garante os acentos ao rodar pelo psql no Windows.

## Decisões de implementação

- **Transação:** cadastrar um professor cujo usuário ainda não existe grava os dois na
  mesma transação. Se o professor for recusado, o usuário também não é gravado (ROLLBACK).
- **Consultas parametrizadas** (`%s`): os valores nunca são colados no texto do SQL,
  o que evita SQL injection.
- **Restrições:** quem garante chaves, `UNIQUE`, `NOT NULL`, `ENUM` e chaves estrangeiras é
  o banco. O programa mostra a mensagem do PostgreSQL traduzida.
- **Turma em semestre inexistente:** o programa oferece cadastrar o semestre na mesma
  transação, porque a turma tem chave estrangeira para a tabela `semestre`.
- **Senha:** nunca é mostrada na tela.

## Efeitos demonstrados (testados)

| Operação | Efeito no banco | Regra do esquema |
|---|---|---|
| Remover usuário | o professor/estudante continua, com `cpf` NULL | `ON DELETE SET NULL` |
| Alterar o CPF de um usuário | o professor passa a apontar para o CPF novo | `ON UPDATE CASCADE` |
| Remover professor | as linhas dele em `leciona` somem; a chefia do departamento e a orientação de planos viram NULL | `CASCADE` e `SET NULL` |
| Alterar a matrícula de um professor | `leciona`, `departamento` e `plano` passam a usar a matrícula nova | `ON UPDATE CASCADE` |
| Remover turma | as linhas da turma em `leciona` e `cursa` somem | `ON DELETE CASCADE` |
