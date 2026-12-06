"""
turma.py - CRUD da tabela universidade.turma

Regras da tabela (vêm do script SQL):
  - id_turma é a chave primária e é gerado pela sequência seq_turma;
  - cod_disc é obrigatório e aponta para disciplina;
  - (ano, semestre) aponta para a tabela semestre: o semestre precisa existir;
  - (cod_disc, numero, semestre, ano) é UNIQUE: não pode haver duas turmas iguais;
  - leciona e cursa apontam para cá com ON DELETE CASCADE.
"""
import bd
import entrada as e
import menus


def listar():
    return bd.consultar("""
        SELECT t.id_turma, t.cod_disc, d.nome AS disciplina, t.numero,
               t.ano, t.semestre,
               COALESCE(string_agg(DISTINCT l.mat_professor, ', '), '') AS professores,
               COUNT(DISTINCT c.mat_estudante) AS alunos
          FROM universidade.turma t
          JOIN universidade.disciplina d ON d.cod_disc = t.cod_disc
          LEFT JOIN universidade.leciona l ON l.id_turma = t.id_turma
          LEFT JOIN universidade.cursa c ON c.id_turma = t.id_turma
         GROUP BY t.id_turma, d.cod_disc
         ORDER BY t.id_turma""")


def buscar(id_turma):
    return bd.consultar_um(
        "SELECT * FROM universidade.turma WHERE id_turma = %s", (id_turma,))


def disciplinas():
    return bd.consultar("""
        SELECT cod_disc, nome, depto_responsavel
          FROM universidade.disciplina ORDER BY cod_disc""")


def semestre_existe(ano, semestre):
    return bd.consultar_um("""
        SELECT 1 AS existe FROM universidade.semestre
         WHERE ano = %s AND semestre = %s""", (ano, semestre)) is not None


def criar_semestre(cur, ano, semestre):
    cur.execute("""
        INSERT INTO universidade.semestre (ano, semestre)
        VALUES (%s, %s) RETURNING *""", (ano, semestre))
    return cur.fetchone()


def inserir(cur, dados):
    cur.execute("""
        INSERT INTO universidade.turma (cod_disc, numero, ano, semestre)
        VALUES (%(cod_disc)s, %(numero)s, %(ano)s, %(semestre)s)
        RETURNING *""", dados)
    return cur.fetchone()


def atualizar(cur, id_turma, dados):
    cur.execute("""
        UPDATE universidade.turma
           SET cod_disc = %(cod_disc)s, numero = %(numero)s,
               ano = %(ano)s, semestre = %(semestre)s
         WHERE id_turma = %(id_turma)s
        RETURNING *""", {**dados, "id_turma": id_turma})
    return cur.fetchone()


def remover(cur, id_turma):
    cur.execute(
        "DELETE FROM universidade.turma WHERE id_turma = %s RETURNING *", (id_turma,))
    return cur.fetchone()


def dependencias(id_turma):
    """Professores (leciona) e alunos (cursa) ligados a esta turma."""
    return {
        "leciona": bd.consultar("""
            SELECT l.id_turma, l.mat_professor, u.nome
              FROM universidade.leciona l
              JOIN universidade.professor p ON p.mat_professor = l.mat_professor
              LEFT JOIN universidade.usuario u ON u.cpf = p.cpf
             WHERE l.id_turma = %s ORDER BY l.mat_professor""", (id_turma,)),
        "cursa": bd.consultar("""
            SELECT c.id_turma, c.mat_estudante, u.nome, c.nota
              FROM universidade.cursa c
              JOIN universidade.estudante s ON s.mat_estudante = c.mat_estudante
              LEFT JOIN universidade.usuario u ON u.cpf = s.cpf
             WHERE c.id_turma = %s ORDER BY c.mat_estudante""", (id_turma,)),
    }


def mostrar_dependencias(deps):
    print(f"   Professores (leciona): {len(deps['leciona'])} linha(s)")
    e.mostrar_tabela(deps["leciona"])
    print(f"   Alunos (cursa): {len(deps['cursa'])} linha(s)")
    e.mostrar_tabela(deps["cursa"])


def ler_dados(atual=None):
    def a(campo):
        return e.NOVO if atual is None else atual[campo]

    print("Disciplinas cadastradas:")
    e.mostrar_tabela(disciplinas())
    return {
        "cod_disc": e.ler_texto("Código da disciplina", obrigatorio=True, maximo=8,
                                atual=a("cod_disc"), maiusculas=True),
        "numero": e.ler_inteiro("Número da turma (ex.: 1)", atual=a("numero"),
                                minimo=1, maximo=99),
        "ano": e.ler_inteiro("Ano", obrigatorio=True, atual=a("ano"),
                             minimo=1900, maximo=2100),
        "semestre": e.ler_inteiro("Semestre (1 ou 2)", obrigatorio=True,
                                  atual=a("semestre"), minimo=1, maximo=2),
    }


def perguntar_semestre(dados):
    """Se o semestre não existe, oferece cadastrá-lo na mesma transação."""
    if semestre_existe(dados["ano"], dados["semestre"]):
        return False
    print(f"\n   O semestre {dados['ano']}/{dados['semestre']} não está cadastrado"
          " na tabela semestre, e a turma tem uma chave estrangeira para ela.")
    if e.confirmar("   Cadastrar o semestre agora, na mesma transação?"):
        return True
    print("   Sem o semestre, o banco vai recusar a gravação (chave estrangeira).")
    return False


def cadastrar():
    print("\n== Cadastrar turma ==")
    dados = ler_dados()
    criar = perguntar_semestre(dados)
    with bd.transacao() as cur:
        if criar:
            criar_semestre(cur, dados["ano"], dados["semestre"])
        linha = inserir(cur, dados)
    e.mostrar_registro(linha, "Turma gravada no banco (o id veio da sequência seq_turma):")


def listar_todas():
    print("\n== Turmas ==")
    e.mostrar_tabela(listar())


def buscar_uma():
    id_turma = e.ler_inteiro("Id da turma", obrigatorio=True)
    linha = buscar(id_turma)
    if linha is None:
        print("   Nenhuma turma com esse id.")
        return
    e.mostrar_registro(linha, "Turma encontrada:")
    print()
    mostrar_dependencias(dependencias(id_turma))


def alterar():
    id_turma = e.ler_inteiro("Id da turma que será alterada", obrigatorio=True)
    atual = buscar(id_turma)
    if atual is None:
        print("   Nenhuma turma com esse id.")
        return
    e.mostrar_registro(atual, "Dados atuais:")
    print("\nDigite os novos valores:")
    dados = ler_dados(atual)
    criar = perguntar_semestre(dados)
    with bd.transacao() as cur:
        if criar:
            criar_semestre(cur, dados["ano"], dados["semestre"])
        nova = atualizar(cur, id_turma, dados)
    e.mostrar_registro(nova, "Turma depois da alteração:")


def remover_uma():
    id_turma = e.ler_inteiro("Id da turma que será removida", obrigatorio=True)
    atual = buscar(id_turma)
    if atual is None:
        print("   Nenhuma turma com esse id.")
        return
    e.mostrar_registro(atual, "Turma:")
    print("\nO que aponta para esta turma hoje:")
    mostrar_dependencias(dependencias(id_turma))
    print("Regra: leciona e cursa usam ON DELETE CASCADE (essas linhas também somem).")
    if not e.confirmar("\nConfirma a remoção?"):
        print("   Remoção cancelada.")
        return
    with bd.transacao() as cur:
        remover(cur, id_turma)
    print("   Turma removida.")
    print("\nEfeito no banco depois da remoção:")
    mostrar_dependencias(dependencias(id_turma))


def menu():
    menus.rodar("Turmas", {
        "1": ("Cadastrar", cadastrar),
        "2": ("Listar todas", listar_todas),
        "3": ("Buscar por id", buscar_uma),
        "4": ("Alterar", alterar),
        "5": ("Remover", remover_uma),
    })
