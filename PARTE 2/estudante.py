"""
estudante.py - CRUD da coleção estudantes (tabela estudante).

Documento:  {_id: mat_estudante, cpf, mc, ano_ingresso}

Como cada restrição é garantida:
  - chave primária: o _id;
  - cpf UNIQUE: índice único parcial "uq_cpf";
  - mc DECIMAL(2): validador aceita só inteiros de -99 a 99 (o PostgreSQL também
    arredonda: 8.3 vira 8, e o programa faz o mesmo);
  - cpf -> usuarios (chave estrangeira): o programa confere antes de gravar;
  - quem aponta para cá (feito pelo programa ao remover):
      vinculos.mat_estudante  ON DELETE SET NULL
      turmas.alunos (cursa)   ON DELETE CASCADE
      planos.mat_estudante    ON DELETE SET NULL, mas é parte da chave primária
                              de plano: o PostgreSQL recusa a remoção, e o
                              programa também.
"""
from decimal import ROUND_HALF_UP, Decimal

import conexao
import entrada as e
import menus
from regras import ErroDeRegra, exigir_referencia


def col():
    return conexao.mongo().estudantes


def listar():
    docs = col().aggregate([
        {"$lookup": {"from": "usuarios", "localField": "cpf",
                     "foreignField": "_id", "as": "usuario"}},
        {"$sort": {"_id": 1}},
    ])
    return [{"mat_estudante": d["_id"],
             "nome": d["usuario"][0]["nome"] if d["usuario"] else None,
             "cpf": d["cpf"], "mc": d["mc"], "ano_ingresso": d["ano_ingresso"]} for d in docs]


def buscar(mat):
    return col().find_one({"_id": mat})


def inserir(doc):
    exigir_referencia("usuarios", doc["cpf"], "cpf")
    col().insert_one(doc)
    return buscar(doc["_id"])


def atualizar(mat, dados):
    exigir_referencia("usuarios", dados["cpf"], "cpf")
    col().update_one({"_id": mat}, {"$set": dados})
    return buscar(mat)


def dependencias(mat):
    db = conexao.mongo()
    turmas = []
    for t in db.turmas.find({"alunos.mat_estudante": mat}).sort("_id"):
        nota = next((a.get("nota") for a in t["alunos"] if a["mat_estudante"] == mat), None)
        turmas.append({"id_turma": t["_id"], "cod_disc": t["cod_disc"], "nota": nota})
    return {
        "vinculos": [{"id_vinculo": v["_id"], "mat_estudante": v["mat_estudante"],
                      "curso": v["curso"], "status": v["status"]}
                     for v in db.vinculos.find({"mat_estudante": mat}).sort("_id")],
        "turmas": turmas,
        "planos": [{"mat_estudante": p["mat_estudante"], "ano": p["ano"],
                    "id_projeto": p["id_projeto"], "mat_professor": p["mat_professor"]}
                   for p in db.planos.find({"mat_estudante": mat})],
    }


def remover(mat):
    if dependencias(mat)["planos"]:
        raise ErroDeRegra(
            "este estudante tem planos. Em plano, mat_estudante faz parte da chave"
            " primária, e a chave estrangeira manda pôr NULL quando o estudante é"
            " removido. Chave primária não pode ser NULL, então o PostgreSQL recusa"
            " a remoção; o programa faz o mesmo.")
    db = conexao.mongo()
    col().delete_one({"_id": mat})
    db.vinculos.update_many({"mat_estudante": mat}, {"$set": {"mat_estudante": None}})
    db.turmas.update_many({"alunos.mat_estudante": mat},
                          {"$pull": {"alunos": {"mat_estudante": mat}}})


def arredondar_mc(valor):
    """Arredonda como o DECIMAL(2) do PostgreSQL (8.3 -> 8, 8.5 -> 9)."""
    return None if valor is None else int(Decimal(str(valor)).quantize(0, ROUND_HALF_UP))


def ler_mc(atual=e.NOVO):
    def converter(bruto):
        try:
            numero = float(bruto.replace(",", "."))
        except ValueError:
            raise ValueError("Digite um número, por exemplo 7,5.") from None
        mc = arredondar_mc(numero)
        if not -99 <= mc <= 99:
            raise ValueError("DECIMAL(2) aceita no máximo dois dígitos (de -99 a 99).")
        if mc != numero:
            print(f"   Como no PostgreSQL (DECIMAL(2)), o valor será guardado como {mc}.")
        return mc
    return e._ler("MC (média)", converter, False, atual)


def ler_dados(atual=None):
    def a(campo):
        return e.NOVO if atual is None else atual.get(campo)

    return {
        "cpf": e.ler_cpf("CPF do usuário (Enter = sem usuário)", obrigatorio=False,
                         atual=a("cpf")),
        "mc": ler_mc(a("mc")),
        "ano_ingresso": e.ler_inteiro("Ano de ingresso", atual=a("ano_ingresso"),
                                      minimo=1900, maximo=2100),
    }


def mostrar_dependencias(deps):
    print(f"   Vínculos: {len(deps['vinculos'])}")
    e.mostrar_tabela(deps["vinculos"])
    print(f"   Turmas que cursa (cursa, dentro de turmas): {len(deps['turmas'])}")
    e.mostrar_tabela(deps["turmas"])
    print(f"   Planos: {len(deps['planos'])}")
    e.mostrar_tabela(deps["planos"])


def cadastrar():
    print("\n== Cadastrar estudante ==")
    mat = e.ler_texto("Matrícula (ex.: E114)", obrigatorio=True, maximo=7, maiusculas=True)
    doc = {"_id": mat, **ler_dados()}
    e.mostrar_documento(inserir(doc), "Documento gravado no MongoDB:", "mat_estudante")


def listar_todos():
    print("\n== Estudantes ==")
    e.mostrar_tabela(listar())


def buscar_um():
    mat = e.ler_texto("Matrícula do estudante", obrigatorio=True, maiusculas=True)
    doc = buscar(mat)
    if doc is None:
        print("   Nenhum estudante com essa matrícula.")
        return
    e.mostrar_documento(doc, "Estudante encontrado:", "mat_estudante")
    print()
    mostrar_dependencias(dependencias(mat))


def alterar():
    mat = e.ler_texto("Matrícula do estudante que será alterado", obrigatorio=True,
                      maiusculas=True)
    atual = buscar(mat)
    if atual is None:
        print("   Nenhum estudante com essa matrícula.")
        return
    e.mostrar_documento(atual, "Dados atuais:", "mat_estudante")
    print("\nDigite os novos valores (a matrícula é o _id e não muda):")
    novo = atualizar(mat, ler_dados(atual))
    e.mostrar_documento(novo, "Documento depois da alteração:", "mat_estudante")


def remover_um():
    mat = e.ler_texto("Matrícula do estudante que será removido", obrigatorio=True,
                      maiusculas=True)
    atual = buscar(mat)
    if atual is None:
        print("   Nenhum estudante com essa matrícula.")
        return
    e.mostrar_documento(atual, "Estudante:", "mat_estudante")
    antes = dependencias(mat)
    print("\nO que aponta para este estudante hoje:")
    mostrar_dependencias(antes)
    print("Regras: vínculos -> SET NULL; turmas (cursa) -> CASCADE; planos -> a remoção é recusada.")
    if not e.confirmar("\nConfirma a remoção?"):
        print("   Remoção cancelada.")
        return
    remover(mat)
    print("   Estudante removido.")
    print("\nEfeito no banco (feito pelo programa):")
    ids = [v["id_vinculo"] for v in antes["vinculos"]]
    vinculos = conexao.mongo().vinculos.find({"_id": {"$in": ids}}).sort("_id")
    print("   Vínculos que eram dele:")
    e.mostrar_tabela([{"id_vinculo": v["_id"], "mat_estudante": v["mat_estudante"],
                       "curso": v["curso"], "status": v["status"]} for v in vinculos])
    print(f"   Turmas em que ele ainda aparece: {len(dependencias(mat)['turmas'])}")


def menu():
    menus.rodar("Estudantes", {
        "1": ("Cadastrar", cadastrar),
        "2": ("Listar todos", listar_todos),
        "3": ("Buscar por matrícula", buscar_um),
        "4": ("Alterar", alterar),
        "5": ("Remover", remover_um),
    })
