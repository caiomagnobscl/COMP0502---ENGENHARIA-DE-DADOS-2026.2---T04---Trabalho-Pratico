import bd
import entrada as e
import menus

CONSULTA = """
    SELECT l.id_turma, t.cod_disc, d.nome AS disciplina, t.ano, t.semestre,
           l.mat_professor, u.nome AS professor
      FROM universidade.leciona l
      JOIN universidade.turma t ON t.id_turma = l.id_turma
      JOIN universidade.disciplina d ON d.cod_disc = t.cod_disc
      JOIN universidade.professor p ON p.mat_professor = l.mat_professor
      LEFT JOIN universidade.usuario u ON u.cpf = p.cpf"""


def listar():
    return bd.consultar(CONSULTA + " ORDER BY l.id_turma, l.mat_professor")


def listar_da_turma(id_turma):
    return bd.consultar(CONSULTA + " WHERE l.id_turma = %s ORDER BY l.mat_professor",
                        (id_turma,))


def inserir(cur, id_turma, mat):
    cur.execute("""
        INSERT INTO universidade.leciona (id_turma, mat_professor)
        VALUES (%s, %s) RETURNING *""", (id_turma, mat))
    return cur.fetchone()


def atualizar(cur, id_turma, mat_atual, mat_novo):
    cur.execute("""
        UPDATE universidade.leciona SET mat_professor = %s
         WHERE id_turma = %s AND mat_professor = %s
        RETURNING *""", (mat_novo, id_turma, mat_atual))
    return cur.fetchone()


def remover(cur, id_turma, mat):
    cur.execute("""
        DELETE FROM universidade.leciona
         WHERE id_turma = %s AND mat_professor = %s
        RETURNING *""", (id_turma, mat))
    return cur.fetchone()



def ler_turma(rotulo="Id da turma"):
    return e.ler_inteiro(rotulo, obrigatorio=True)


def ler_matricula(rotulo="Matrícula do professor"):
    return e.ler_texto(rotulo, obrigatorio=True, maximo=7, maiusculas=True)


def cadastrar():
    print("\n== Associar professor a uma turma ==")
    id_turma = ler_turma()
    mat = ler_matricula()
    with bd.transacao() as cur:
        inserir(cur, id_turma, mat)
    print("\nAssociação gravada. Professores da turma agora:")
    e.mostrar_tabela(listar_da_turma(id_turma))


def listar_todas():
    print("\n== Leciona (professor x turma) ==")
    e.mostrar_tabela(listar())


def buscar_da_turma():
    id_turma = ler_turma()
    e.mostrar_tabela(listar_da_turma(id_turma))


def alterar():
    print("\n== Trocar o professor de uma turma ==")
    id_turma = ler_turma()
    print("Professores desta turma hoje:")
    e.mostrar_tabela(listar_da_turma(id_turma))
    mat_atual = ler_matricula("Matrícula do professor que sai")
    mat_novo = ler_matricula("Matrícula do professor que entra")
    with bd.transacao() as cur:
        linha = atualizar(cur, id_turma, mat_atual, mat_novo)
    if linha is None:
        print("   Essa associação não existe; nada foi alterado.")
        return
    print("\nProfessores da turma depois da troca:")
    e.mostrar_tabela(listar_da_turma(id_turma))


def remover_uma():
    print("\n== Remover professor de uma turma ==")
    id_turma = ler_turma()
    print("Professores desta turma hoje:")
    e.mostrar_tabela(listar_da_turma(id_turma))
    mat = ler_matricula()
    if not e.confirmar("Confirma a remoção?"):
        print("   Remoção cancelada.")
        return
    with bd.transacao() as cur:
        linha = remover(cur, id_turma, mat)
    if linha is None:
        print("   Essa associação não existe; nada foi removido.")
        return
    print("\nProfessores da turma depois da remoção:")
    e.mostrar_tabela(listar_da_turma(id_turma))


def menu():
    menus.rodar("Leciona (professor x turma)", {
        "1": ("Associar professor a uma turma", cadastrar),
        "2": ("Listar todas as associações", listar_todas),
        "3": ("Ver professores de uma turma", buscar_da_turma),
        "4": ("Trocar o professor de uma turma", alterar),
        "5": ("Remover professor de uma turma", remover_uma),
    })
