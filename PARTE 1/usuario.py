"""
usuario.py - CRUD da tabela universidade.usuario

O arquivo tem duas partes:
  1) funções que falam com o banco (só SQL, sem input/print);
  2) a tela: as funções que conversam com quem usa o programa.

Regras da tabela (vêm do script SQL):
  - cpf é a chave primária; nome é obrigatório (NOT NULL); login é UNIQUE;
  - email e telefone são listas (VARCHAR[]);
  - professor.cpf e estudante.cpf apontam para cá com
    ON DELETE SET NULL e ON UPDATE CASCADE.
"""
import bd
import entrada as e
import menus


def listar():
    return bd.consultar("""
        SELECT cpf, nome, data_nascimento, email, telefone, login
          FROM universidade.usuario
         ORDER BY nome, cpf""")


def buscar(cpf):
    return bd.consultar_um(
        "SELECT * FROM universidade.usuario WHERE cpf = %s", (cpf,))


def inserir(cur, dados):
    cur.execute("""
        INSERT INTO universidade.usuario
               (cpf, nome, data_nascimento, email, telefone, login, senha)
        VALUES (%(cpf)s, %(nome)s, %(data_nascimento)s, %(email)s,
                %(telefone)s, %(login)s, %(senha)s)
        RETURNING *""", dados)
    return cur.fetchone() 


def atualizar(cur, cpf_atual, dados):
    cur.execute("""
        UPDATE universidade.usuario
           SET cpf = %(cpf)s, nome = %(nome)s,
               data_nascimento = %(data_nascimento)s, email = %(email)s,
               telefone = %(telefone)s, login = %(login)s, senha = %(senha)s
         WHERE cpf = %(cpf_atual)s
        RETURNING *""", {**dados, "cpf_atual": cpf_atual})
    return cur.fetchone()


def remover(cur, cpf):
    cur.execute(
        "DELETE FROM universidade.usuario WHERE cpf = %s RETURNING *", (cpf,))
    return cur.fetchone()


def quem_usa(cpf):
    """Professores e estudantes ligados a este CPF."""
    return bd.consultar("""
        SELECT 'professor' AS tabela, mat_professor AS matricula, cpf
          FROM universidade.professor WHERE cpf = %(cpf)s
        UNION ALL
        SELECT 'estudante', mat_estudante, cpf
          FROM universidade.estudante WHERE cpf = %(cpf)s""", {"cpf": cpf})


def reler(ligacoes):
    """Lê de novo, pela matrícula, os professores/estudantes de uma lista."""
    if not ligacoes:
        return []
    return bd.consultar("""
        SELECT 'professor' AS tabela, mat_professor AS matricula, cpf
          FROM universidade.professor WHERE mat_professor = ANY(%(m)s)
        UNION ALL
        SELECT 'estudante', mat_estudante, cpf
          FROM universidade.estudante WHERE mat_estudante = ANY(%(m)s)""",
        {"m": [l["matricula"] for l in ligacoes]})


def ler_dados(atual=None, cpf=None):
    """Pergunta os campos do usuário. 'atual' traz os valores de hoje (alteração)."""
    def a(campo):
        return e.NOVO if atual is None else atual[campo]

    dados = {}
    dados["cpf"] = cpf if cpf is not None else e.ler_cpf("CPF", atual=a("cpf"))
    dados["nome"] = e.ler_texto("Nome", obrigatorio=True, maximo=100, atual=a("nome"))
    dados["data_nascimento"] = e.ler_data("Data de nascimento (dd/mm/aaaa)",
                                          atual=a("data_nascimento"))
    dados["email"] = e.ler_lista("E-mails", atual=a("email"))
    dados["telefone"] = e.ler_lista("Telefones", atual=a("telefone"))
    dados["login"] = e.ler_texto("Login", maximo=45, atual=a("login"))
    dados["senha"] = e.ler_texto("Senha (não aparece enquanto você digita)",
                                 maximo=32, atual=a("senha"), oculto=True)
    return dados


def cadastrar():
    print("\n== Cadastrar usuário ==")
    dados = ler_dados()
    with bd.transacao() as cur:
        linha = inserir(cur, dados)
    e.mostrar_registro(linha, "Usuário gravado no banco:", ocultar=("senha",))


def listar_todos():
    print("\n== Usuários ==")
    e.mostrar_tabela(listar())


def buscar_um():
    cpf = e.ler_cpf("CPF do usuário")
    linha = buscar(cpf)
    if linha is None:
        print("   Nenhum usuário com esse CPF.")
        return
    e.mostrar_registro(linha, "Usuário encontrado:", ocultar=("senha",))
    print("\nLigado a:")
    e.mostrar_tabela(quem_usa(cpf))


def alterar():
    cpf = e.ler_cpf("CPF do usuário que será alterado")
    atual = buscar(cpf)
    if atual is None:
        print("   Nenhum usuário com esse CPF.")
        return
    e.mostrar_registro(atual, "Dados atuais:", ocultar=("senha",))
    print("\nDigite os novos valores:")
    dados = ler_dados(atual)
    ligacoes = quem_usa(cpf)
    with bd.transacao() as cur:
        nova = atualizar(cur, cpf, dados)
    e.mostrar_registro(nova, "Usuário depois da alteração:", ocultar=("senha",))
    if dados["cpf"] != atual["cpf"] and ligacoes:
        print("\nEfeito do ON UPDATE CASCADE: quem apontava para o CPF antigo"
              " agora aponta para o novo:")
        e.mostrar_tabela(reler(ligacoes))


def remover_um():
    cpf = e.ler_cpf("CPF do usuário que será removido")
    atual = buscar(cpf)
    if atual is None:
        print("   Nenhum usuário com esse CPF.")
        return
    e.mostrar_registro(atual, "Usuário:", ocultar=("senha",))
    ligacoes = quem_usa(cpf)
    if ligacoes:
        print("\nEste CPF está ligado a:")
        e.mostrar_tabela(ligacoes)
        print("Pela regra ON DELETE SET NULL, esses registros continuam"
              " existindo, mas ficam sem CPF.")
    if not e.confirmar("\nConfirma a remoção?"):
        print("   Remoção cancelada.")
        return
    with bd.transacao() as cur:
        remover(cur, cpf)
    print("   Usuário removido.")
    if ligacoes:
        print("\nEfeito no banco (ON DELETE SET NULL):")
        e.mostrar_tabela(reler(ligacoes))


def menu():
    menus.rodar("Usuários", {
        "1": ("Cadastrar", cadastrar),
        "2": ("Listar todos", listar_todos),
        "3": ("Buscar por CPF", buscar_um),
        "4": ("Alterar", alterar),
        "5": ("Remover", remover_um),
    })
