"""
usuario.py - CRUD da coleção usuarios (tabela usuario).

Documento:
  {_id: cpf, nome, data_nascimento, email: [...], telefone: [...], login, senha}

Como cada restrição é garantida:
  - chave primária: o _id (o MongoDB não aceita dois documentos com o mesmo _id);
  - nome obrigatório, tipos e tamanhos: validador $jsonSchema (esquema.py);
  - login UNIQUE: índice único parcial "usuario_login_key";
  - professores.cpf e estudantes.cpf apontam para cá (ON DELETE SET NULL e
    ON UPDATE CASCADE): o programa aplica essas ações ao remover ou trocar o CPF.
"""
import conexao
import entrada as e
import menus
from regras import ErroDeRegra


def col():
    return conexao.mongo().usuarios


def listar():
    return list(col().find({}, {"senha": 0}).sort([("nome", 1), ("_id", 1)]))


def buscar(cpf):
    return col().find_one({"_id": cpf})


def inserir(doc):
    col().insert_one(doc)
    return buscar(doc["_id"])


def quem_usa(cpf):
    """Professores e estudantes que apontam para este CPF."""
    db = conexao.mongo()
    return ([{"coleção": "professores", "matricula": p["_id"], "cpf": p["cpf"]}
             for p in db.professores.find({"cpf": cpf})] +
            [{"coleção": "estudantes", "matricula": s["_id"], "cpf": s["cpf"]}
             for s in db.estudantes.find({"cpf": cpf})])


def reler(ligacoes):
    """Lê de novo, pela matrícula, os documentos de uma lista de quem_usa()."""
    db = conexao.mongo()
    return [{"coleção": l["coleção"], "matricula": l["matricula"],
             "cpf": db[l["coleção"]].find_one({"_id": l["matricula"]})["cpf"]}
            for l in ligacoes]


def atualizar(cpf_atual, dados):
    """'dados' traz todos os campos; o _id (CPF) pode ter mudado."""
    cpf_novo = dados["_id"]
    if cpf_novo == cpf_atual:
        col().update_one({"_id": cpf_atual},
                         {"$set": {k: v for k, v in dados.items() if k != "_id"}})
        return buscar(cpf_atual)

    if buscar(cpf_novo) is not None:
        raise ErroDeRegra(f"Chave primária: já existe usuário com o CPF {cpf_novo}.")
    antigo = buscar(cpf_atual)
    col().delete_one({"_id": cpf_atual}) 
    try:
        col().insert_one(dados)
    except Exception:
        col().insert_one(antigo)  
        raise
    db = conexao.mongo()
    db.professores.update_many({"cpf": cpf_atual}, {"$set": {"cpf": cpf_novo}})
    db.estudantes.update_many({"cpf": cpf_atual}, {"$set": {"cpf": cpf_novo}})
    return buscar(cpf_novo)


def remover(cpf):
    col().delete_one({"_id": cpf})
    db = conexao.mongo()
    db.professores.update_many({"cpf": cpf}, {"$set": {"cpf": None}})
    db.estudantes.update_many({"cpf": cpf}, {"$set": {"cpf": None}})


def ler_dados(atual=None):
    def a(campo):
        return e.NOVO if atual is None else atual.get(campo)

    return {
        "_id": e.ler_cpf("CPF", atual=a("_id")),
        "nome": e.ler_texto("Nome", obrigatorio=True, maximo=100, atual=a("nome")),
        "data_nascimento": e.ler_data("Data de nascimento (dd/mm/aaaa)",
                                      atual=a("data_nascimento")),
        "email": e.ler_lista("E-mails", atual=a("email")),
        "telefone": e.ler_lista("Telefones", atual=a("telefone")),
        "login": e.ler_texto("Login", maximo=45, atual=a("login")),
        "senha": e.ler_texto("Senha (não aparece enquanto você digita)", maximo=32,
                              atual=a("senha"), oculto=True),
    }


def cadastrar():
    print("\n== Cadastrar usuário ==")
    doc = inserir(ler_dados())
    e.mostrar_documento(doc, "Documento gravado no MongoDB:", "cpf", ocultar=("senha",))


def listar_todos():
    print("\n== Usuários ==")
    e.mostrar_tabela(listar(), ["_id", "nome", "data_nascimento", "email", "telefone", "login"])


def buscar_um():
    cpf = e.ler_cpf("CPF do usuário")
    doc = buscar(cpf)
    if doc is None:
        print("   Nenhum usuário com esse CPF.")
        return
    e.mostrar_documento(doc, "Usuário encontrado:", "cpf", ocultar=("senha",))
    print("\nQuem aponta para este CPF:")
    e.mostrar_tabela(quem_usa(cpf))


def alterar():
    cpf = e.ler_cpf("CPF do usuário que será alterado")
    atual = buscar(cpf)
    if atual is None:
        print("   Nenhum usuário com esse CPF.")
        return
    e.mostrar_documento(atual, "Dados atuais:", "cpf", ocultar=("senha",))
    print("\nDigite os novos valores:")
    dados = ler_dados(atual)
    ligacoes = quem_usa(cpf)
    novo = atualizar(cpf, dados)
    e.mostrar_documento(novo, "Documento depois da alteração:", "cpf", ocultar=("senha",))
    if dados["_id"] != cpf and ligacoes:
        print("\nEfeito do ON UPDATE CASCADE (feito pelo programa):")
        e.mostrar_tabela(reler(ligacoes))


def remover_um():
    cpf = e.ler_cpf("CPF do usuário que será removido")
    atual = buscar(cpf)
    if atual is None:
        print("   Nenhum usuário com esse CPF.")
        return
    e.mostrar_documento(atual, "Usuário:", "cpf", ocultar=("senha",))
    ligacoes = quem_usa(cpf)
    if ligacoes:
        print("\nQuem aponta para este CPF:")
        e.mostrar_tabela(ligacoes)
        print("Regra ON DELETE SET NULL: eles continuam existindo, mas ficam sem CPF.")
    if not e.confirmar("\nConfirma a remoção?"):
        print("   Remoção cancelada.")
        return
    remover(cpf)
    print("   Usuário removido.")
    if ligacoes:
        print("\nEfeito no banco (ON DELETE SET NULL, feito pelo programa):")
        e.mostrar_tabela(reler(ligacoes))


def menu():
    menus.rodar("Usuários", {
        "1": ("Cadastrar", cadastrar),
        "2": ("Listar todos", listar_todos),
        "3": ("Buscar por CPF", buscar_um),
        "4": ("Alterar", alterar),
        "5": ("Remover", remover_um),
    })
