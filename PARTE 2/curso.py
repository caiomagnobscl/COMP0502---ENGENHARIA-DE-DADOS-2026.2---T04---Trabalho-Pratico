"""
curso.py - CRUD da coleção cursos (tabela curso).

Documento:  {_id: idCurso, nome, grau, turno, campus, nivel}

Como cada restrição é garantida:
  - chave primária: o _id, gerado pelo contador "cursos" (faz o papel do SERIAL);
  - nome e turno obrigatórios, grau/turno/nivel só com os valores do ENUM:
    validador $jsonSchema;
  - UNIQUE (nome, turno, campus, nivel): índice único parcial "uq_curso";
  - vinculos.curso aponta para cá com ON DELETE SET NULL: feito pelo programa.
"""
import conexao
import entrada as e
import esquema
import menus
from regras import proximo_id


def col():
    return conexao.mongo().cursos


def listar():
    return list(col().find().sort("_id"))


def buscar(id_curso):
    return col().find_one({"_id": id_curso})


def inserir(dados):
    doc = {"_id": proximo_id("cursos"), **dados}
    col().insert_one(doc)
    return buscar(doc["_id"])


def atualizar(id_curso, dados):
    col().update_one({"_id": id_curso}, {"$set": dados})
    return buscar(id_curso)


def vinculos_do_curso(id_curso):
    return [{"id_vinculo": v["_id"], "mat_estudante": v["mat_estudante"],
             "curso": v["curso"], "status": v["status"]}
            for v in conexao.mongo().vinculos.find({"curso": id_curso}).sort("_id")]


def remover(id_curso):
    col().delete_one({"_id": id_curso})
    # ON DELETE SET NULL: os vínculos continuam, sem curso
    conexao.mongo().vinculos.update_many({"curso": id_curso}, {"$set": {"curso": None}})


def ler_dados(atual=None):
    def a(campo):
        return e.NOVO if atual is None else atual.get(campo)

    return {
        "nome": e.ler_texto("Nome do curso", obrigatorio=True, maximo=100, atual=a("nome")),
        "grau": e.escolher("Grau", esquema.GRAU, atual=a("grau")),
        "turno": e.escolher("Turno", esquema.TURNO, obrigatorio=True, atual=a("turno")),
        "campus": e.ler_texto("Campus", maximo=100, atual=a("campus")),
        "nivel": e.escolher("Nível", esquema.NIVEL, atual=a("nivel")),
    }


def cadastrar():
    print("\n== Cadastrar curso ==")
    doc = inserir(ler_dados())
    e.mostrar_documento(doc, "Documento gravado (o _id veio do contador 'cursos'):", "idCurso")


def listar_todos():
    print("\n== Cursos ==")
    e.mostrar_tabela(listar())


def buscar_um():
    id_curso = e.ler_inteiro("Id do curso", obrigatorio=True)
    doc = buscar(id_curso)
    if doc is None:
        print("   Nenhum curso com esse id.")
        return
    e.mostrar_documento(doc, "Curso encontrado:", "idCurso")
    print("\nVínculos neste curso:")
    e.mostrar_tabela(vinculos_do_curso(id_curso))


def alterar():
    id_curso = e.ler_inteiro("Id do curso que será alterado", obrigatorio=True)
    atual = buscar(id_curso)
    if atual is None:
        print("   Nenhum curso com esse id.")
        return
    e.mostrar_documento(atual, "Dados atuais:", "idCurso")
    print("\nDigite os novos valores:")
    e.mostrar_documento(atualizar(id_curso, ler_dados(atual)), "Documento depois da alteração:",
                        "idCurso")


def remover_um():
    id_curso = e.ler_inteiro("Id do curso que será removido", obrigatorio=True)
    atual = buscar(id_curso)
    if atual is None:
        print("   Nenhum curso com esse id.")
        return
    e.mostrar_documento(atual, "Curso:", "idCurso")
    antes = vinculos_do_curso(id_curso)
    print("\nVínculos neste curso:")
    e.mostrar_tabela(antes)
    print("Regra ON DELETE SET NULL: os vínculos continuam, mas ficam sem curso.")
    if not e.confirmar("\nConfirma a remoção?"):
        print("   Remoção cancelada.")
        return
    remover(id_curso)
    print("   Curso removido.")
    print("\nEfeito no banco (ON DELETE SET NULL, feito pelo programa):")
    ids = [v["id_vinculo"] for v in antes]
    e.mostrar_tabela([{"id_vinculo": v["_id"], "mat_estudante": v["mat_estudante"],
                       "curso": v["curso"], "status": v["status"]}
                      for v in conexao.mongo().vinculos.find({"_id": {"$in": ids}}).sort("_id")])


def menu():
    menus.rodar("Cursos", {
        "1": ("Cadastrar", cadastrar),
        "2": ("Listar todos", listar_todos),
        "3": ("Buscar por id", buscar_um),
        "4": ("Alterar", alterar),
        "5": ("Remover", remover_um),
    })
