"""
professor.py - CRUD da tabela universidade.professor

Regras da tabela (vêm do script SQL):
  - mat_professor é a chave primária (até 7 caracteres);
  - cpf é UNIQUE e aponta para usuario (o nome do professor fica lá);
  - departamento aponta para departamento(cod_depto);
  - formacao e tipo_jornada_trabalho são ENUMs (só aceitam valores da lista);
  - leciona aponta para cá com ON DELETE CASCADE / ON UPDATE CASCADE;
  - departamento.chefe e plano.mat_professor apontam para cá com
    ON DELETE SET NULL / ON UPDATE CASCADE.
"""
import psycopg

import bd
import entrada as e
import menus
import usuario


def listar():
    return bd.consultar("""
        SELECT p.mat_professor, u.nome, p.cpf, p.departamento, p.formacao,
               p.tipo_jornada_trabalho AS jornada, p.salario, p.data_admissao
          FROM universidade.professor p
          LEFT JOIN universidade.usuario u ON u.cpf = p.cpf
         ORDER BY length(p.mat_professor), p.mat_professor""")


def buscar(mat):
    return bd.consultar_um("""
        SELECT p.*, u.nome
          FROM universidade.professor p
          LEFT JOIN universidade.usuario u ON u.cpf = p.cpf
         WHERE p.mat_professor = %s""", (mat,))


def departamentos():
    return bd.consultar(
        "SELECT cod_depto, nome FROM universidade.departamento ORDER BY cod_depto")


def inserir(cur, dados):
    cur.execute("""
        INSERT INTO universidade.professor
               (mat_professor, cpf, departamento, formacao, data_admissao,
                tipo_jornada_trabalho, salario)
        VALUES (%(mat_professor)s, %(cpf)s, %(departamento)s, %(formacao)s,
                %(data_admissao)s, %(tipo_jornada_trabalho)s, %(salario)s)
        RETURNING *""", dados)
    return cur.fetchone()


def atualizar(cur, mat_atual, dados):
    cur.execute("""
        UPDATE universidade.professor
           SET mat_professor = %(mat_professor)s, cpf = %(cpf)s,
               departamento = %(departamento)s, formacao = %(formacao)s,
               data_admissao = %(data_admissao)s,
               tipo_jornada_trabalho = %(tipo_jornada_trabalho)s,
               salario = %(salario)s
         WHERE mat_professor = %(mat_atual)s
        RETURNING *""", {**dados, "mat_atual": mat_atual})
    return cur.fetchone()


def remover(cur, mat):
    cur.execute(
        "DELETE FROM universidade.professor WHERE mat_professor = %s RETURNING *",
        (mat,))
    return cur.fetchone()


def dependencias(mat):
    """Tudo o que aponta para este professor em outras tabelas."""
    return {
        "leciona": bd.consultar("""
            SELECT id_turma, mat_professor FROM universidade.leciona
             WHERE mat_professor = %s ORDER BY id_turma""", (mat,)),
        "departamento": bd.consultar("""
            SELECT cod_depto, nome, chefe FROM universidade.departamento
             WHERE chefe = %s ORDER BY cod_depto""", (mat,)),
        "plano": bd.consultar("""
            SELECT id_projeto, mat_estudante, ano, mat_professor
              FROM universidade.plano
             WHERE mat_professor = %s ORDER BY mat_estudante""", (mat,)),
    }


def reler_depois_de_remover(mat, antes):
    """Lê de novo os registros que apontavam para o professor removido."""
    deptos = [d["cod_depto"] for d in antes["departamento"]]
    alunos = [p["mat_estudante"] for p in antes["plano"]]
    return {
        "leciona": dependencias(mat)["leciona"],
        "departamento": bd.consultar("""
            SELECT cod_depto, nome, chefe FROM universidade.departamento
             WHERE cod_depto = ANY(%s) ORDER BY cod_depto""", (deptos,)) if deptos else [],
        "plano": bd.consultar("""
            SELECT id_projeto, mat_estudante, ano, mat_professor
              FROM universidade.plano
             WHERE mat_estudante = ANY(%s) ORDER BY mat_estudante""", (alunos,)) if alunos else [],
    }


def mostrar_dependencias(deps):
    print(f"   Turmas em leciona: {len(deps['leciona'])} linha(s)")
    e.mostrar_tabela(deps["leciona"])
    print("   Departamentos que chefia:")
    e.mostrar_tabela(deps["departamento"])
    print("   Planos que orienta:")
    e.mostrar_tabela(deps["plano"])


def ler_dados(atual=None):
    """Pergunta os campos do professor (menos o CPF, no cadastro)."""
    def a(campo):
        return e.NOVO if atual is None else atual[campo]

    dados = {}
    dados["mat_professor"] = e.ler_texto("Matrícula (ex.: P1600)", obrigatorio=True,
                                         maximo=7, atual=a("mat_professor"),
                                         maiusculas=True)
    if atual is not None:
        dados["cpf"] = e.ler_cpf("CPF do usuário", obrigatorio=False, atual=a("cpf"))
    print("Departamentos cadastrados:")
    e.mostrar_tabela(departamentos())
    dados["departamento"] = e.ler_texto("Código do departamento", maximo=5,
                                        atual=a("departamento"), maiusculas=True)
    dados["formacao"] = e.escolher("Formação", bd.valores_enum("tipo_formacao"),
                                   atual=a("formacao"))
    dados["tipo_jornada_trabalho"] = e.escolher(
        "Jornada de trabalho", bd.valores_enum("tipo_jornada"),
        atual=a("tipo_jornada_trabalho"))
    dados["data_admissao"] = e.ler_data("Data de admissão (dd/mm/aaaa)",
                                        atual=a("data_admissao"))
    dados["salario"] = e.ler_decimal("Salário", atual=a("salario"))
    return dados


def cadastrar():
    print("\n== Cadastrar professor ==")
    cpf = e.ler_cpf("CPF do professor")
    existente = usuario.buscar(cpf)
    novo_usuario = None
    if existente:
        print(f"   Usuário encontrado: {existente['nome']}")
    else:
        print("   Não existe usuário com esse CPF. Informe os dados dele.")
        print("   (o usuário e o professor serão gravados na MESMA transação)")
        novo_usuario = usuario.ler_dados(cpf=cpf)
    print("\nDados do professor:")
    dados = ler_dados()
    dados["cpf"] = cpf
    try:
        with bd.transacao() as cur:
            if novo_usuario:
                usuario.inserir(cur, novo_usuario)
            linha = inserir(cur, dados)
    except psycopg.Error as erro:
        print("\n" + bd.explicar_erro(erro))
        if novo_usuario:
            print("   ROLLBACK: nada foi gravado, nem o usuário, que estava na"
                  " mesma transação do professor.")
        else:
            print("   ROLLBACK: nada foi gravado.")
        return
    if novo_usuario:
        print("\n   Usuário e professor gravados juntos (COMMIT).")
    e.mostrar_registro(linha, "Professor gravado no banco:")


def listar_todos():
    print("\n== Professores ==")
    e.mostrar_tabela(listar())


def buscar_um():
    mat = e.ler_texto("Matrícula do professor", obrigatorio=True, maiusculas=True)
    linha = buscar(mat)
    if linha is None:
        print("   Nenhum professor com essa matrícula.")
        return
    e.mostrar_registro(linha, "Professor encontrado:")
    print()
    mostrar_dependencias(dependencias(mat))


def alterar():
    mat = e.ler_texto("Matrícula do professor que será alterado", obrigatorio=True,
                      maiusculas=True)
    atual = buscar(mat)
    if atual is None:
        print("   Nenhum professor com essa matrícula.")
        return
    e.mostrar_registro(atual, "Dados atuais:")
    print("\nDigite os novos valores:")
    dados = ler_dados(atual)
    with bd.transacao() as cur:
        nova = atualizar(cur, mat, dados)
    e.mostrar_registro(nova, "Professor depois da alteração:")
    if dados["mat_professor"] != mat:
        print("\nEfeito do ON UPDATE CASCADE: as outras tabelas já usam a matrícula nova:")
        mostrar_dependencias(dependencias(dados["mat_professor"]))


def remover_um():
    mat = e.ler_texto("Matrícula do professor que será removido", obrigatorio=True,
                      maiusculas=True)
    atual = buscar(mat)
    if atual is None:
        print("   Nenhum professor com essa matrícula.")
        return
    e.mostrar_registro(atual, "Professor:")
    antes = dependencias(mat)
    print("\nO que aponta para este professor hoje:")
    mostrar_dependencias(antes)
    print("Regras: leciona usa ON DELETE CASCADE (as linhas somem);"
          " departamento.chefe e plano.mat_professor usam ON DELETE SET NULL.")
    if not e.confirmar("\nConfirma a remoção?"):
        print("   Remoção cancelada.")
        return
    with bd.transacao() as cur:
        remover(cur, mat)
    print("   Professor removido.")
    print("\nEfeito no banco depois da remoção:")
    mostrar_dependencias(reler_depois_de_remover(mat, antes))


def menu():
    menus.rodar("Professores", {
        "1": ("Cadastrar", cadastrar),
        "2": ("Listar todos", listar_todos),
        "3": ("Buscar por matrícula", buscar_um),
        "4": ("Alterar", alterar),
        "5": ("Remover", remover_um),
    })
