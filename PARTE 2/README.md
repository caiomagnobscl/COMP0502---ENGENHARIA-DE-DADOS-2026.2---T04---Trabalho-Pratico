# Parte 2 — Modelagem e CRUD NoSQL (MongoDB na Amazon EC2)

- **Mapeamento:** as 16 tabelas do esquema `universidade` foram mapeadas para 14 coleções do
  MongoDB, com as restrições do relacional.
- **CRUD:** o programa faz o CRUD de usuários, estudantes, vínculos e cursos e mostra o efeito
  de cada operação no banco.
- **Pesquisa e decisões de modelagem:** estão em [`MODELAGEM.md`](MODELAGEM.md).

## Estrutura

| Arquivo | O que faz |
|---|---|
| `esquema.py` | o projeto lógico: coleções, validadores `$jsonSchema`, índices e chaves estrangeiras |
| `migrar.py` | cria as coleções e copia as linhas originais do script SQL (as 16 tabelas) |
| `main.py` | menu principal, resumo do banco e verificação de integridade |
| `usuario.py`, `estudante.py`, `vinculo.py`, `curso.py` | o CRUD de cada coleção |
| `regras.py` | chaves estrangeiras feitas pelo programa, contadores (SERIAL) e mensagens de erro |
| `conexao.py` | conexão com o MongoDB (EC2) e com o PostgreSQL (RDS, só para a migração) |
| `entrada.py`, `menus.py` | leitura do teclado, tabelas na tela e laço dos menus |
| `sql/universidade-dump-corrigido.sql` | o script do professor, lido pela migração |

## Como executar

1. Instale as bibliotecas: `py -m pip install -r requirements.txt`
2. Confira o arquivo `.env`(IP da EC2 e dados do RDS).
3. Crie o banco no MongoDB: `py migrar.py`
4. Execute o CRUD: `py main.py`

O `migrar.py` carrega o script SQL num esquema temporário do PostgreSQL, dentro de uma
transação, lê as tabelas e desfaz tudo com ROLLBACK. O esquema `universidade` da Parte 1 não é
alterado.

## Consultas para os prints (MongoDB Compass, campo *Filter*)

| Para mostrar | Coleção | Filtro |
|---|---|---|
| um usuário | `usuarios` | `{ _id: "33333333301" }` |
| professores sem CPF (depois de remover o usuário) | `professores` | `{ cpf: null }` |
| vínculos de um curso | `vinculos` | `{ curso: 1 }` |
| turmas em que um aluno está | `turmas` | `{ "alunos.mat_estudante": "E101" }` |
| o validador de uma coleção | qualquer | aba *Validation* |
| os índices únicos | qualquer | aba *Indexes* |

## Efeitos demonstrados (testados)

| Operação | Efeito | Regra do esquema |
|---|---|---|
| remover usuário | professor/estudante continua, com `cpf` null | `ON DELETE SET NULL` |
| trocar o CPF de um usuário | professor/estudante passa a apontar para o CPF novo | `ON UPDATE CASCADE` |
| remover estudante | vínculos ficam sem estudante; ele sai das listas `alunos` das turmas | `SET NULL` e `CASCADE` |
| remover estudante com plano | recusado, como no PostgreSQL | chave primária de `plano` |
| remover curso | vínculos ficam sem curso | `ON DELETE SET NULL` |
| cadastrar com referência inexistente | recusado | chave estrangeira |
| valor fora do ENUM, campo obrigatório vazio, campo a mais | recusado pelo validador | domínio e NOT NULL |
| login, CPF ou curso repetido | recusado pelo índice único | `UNIQUE` |
