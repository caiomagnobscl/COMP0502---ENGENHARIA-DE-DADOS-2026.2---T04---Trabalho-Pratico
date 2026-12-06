"""
vinculo.py - CRUD da coleção vinculos (tabela vinculo: o curso de um estudante).

Documento:  {_id: idVinculo, mat_estudante, curso, data_entrada, status, data_saida}

Como cada restrição é garantida:
  - chave primária: o _id, gerado pelo contador "vinculos" (faz o papel do SERIAL);
  - status só com os valores do ENUM, tipos dos campos: validador $jsonSchema;
  - mat_estudante -> estudantes e curso -> cursos (chaves estrangeiras):
    o programa confere se existem antes de gravar.
"""
import conexao
import entrada as e
import esquema
import menus
from regras import exigir_referencia, proximo_id


def col():
    return conexao.mongo().vinculos


def listar():
    docs = col().aggregate([
        {"$lookup": {"from": "cursos", "localField": "curso", "foreignField": "_id",
                     "as": "c"}},
        {"$sort": {"_id": 1}},
    ])
    return [{"id_vinculo": d["_id"], "mat_estudante": d["mat_estudante"], "curso": d["curso"],
             "nome_do_curso": d["c"][0]["nome"] if d["c"] else None,
             "data_entrada": d["data_entrada"], "status": d["status"],
             "data_saida": d["data_saida"]} for d in docs]


def buscar(id_vinculo):
    return col().find_one({"_id": id_vinculo})


def conferir_referencias(dados):
    exigir_referencia("estudantes", dados["mat_estudante"], "mat_estudante")
    exigir_referencia("cursos", dados["curso"], "curso")


def inserir(dados):
    conferir_referencias(dados)
    doc = {"_id": proximo_id("vinculos"), **dados}
    col().insert_one(doc)
    return buscar(doc["_id"])


def atualizar(id_vinculo, dados):
    conferir_referencias(dados)
    col().update_one({"_id": id_vinculo}, {"$set": dados})
    return buscar(id_vinculo)


def remover(id_vinculo):
    col().delete_one({"_id": id_vinculo})


def ler_dados(atual=None):
    def a(campo):
        return e.NOVO if atual is None else atual.get(campo)

    print("Cursos cadastrados:")
    e.mostrar_tabela([{"id": c["_id"], "nome": c["nome"], "turno": c["turno"],
                       "campus": c["campus"]} for c in conexao.mongo().cursos.find().sort("_id")])
    return {
        "mat_estudante": e.ler_texto("Matrícula do estudante (ex.: E101)", maximo=7,
                                     atual=a("mat_estudante"), maiusculas=True),
        "curso": e.ler_inteiro("Id do curso", atual=a("curso")),
        "data_entrada": e.ler_data("Data de entrada (dd/mm/aaaa)", atual=a("data_entrada")),
        "status": e.escolher("Status", esquema.STATUS, atual=a("status")),
        "data_saida": e.ler_data("Data de saída (dd/mm/aaaa)", atual=a("data_saida")),
    }


def cadastrar():
    print("\n== Cadastrar vínculo ==")
    doc = inserir(ler_dados())
    e.mostrar_documento(doc, "Documento gravado (o _id veio do contador 'vinculos'):",
                        "idVinculo")


def listar_todos():
    print("\n== Vínculos ==")
    e.mostrar_tabela(listar())


def buscar_um():
    id_vinculo = e.ler_inteiro("Id do vínculo", obrigatorio=True)
    doc = buscar(id_vinculo)
    if doc is None:
        print("   Nenhum vínculo com esse id.")
        return
    e.mostrar_documento(doc, "Vínculo encontrado:", "idVinculo")


def alterar():
    id_vinculo = e.ler_inteiro("Id do vínculo que será alterado", obrigatorio=True)
    atual = buscar(id_vinculo)
    if atual is None:
        print("   Nenhum vínculo com esse id.")
        return
    e.mostrar_documento(atual, "Dados atuais:", "idVinculo")
    print("\nDigite os novos valores:")
    e.mostrar_documento(atualizar(id_vinculo, ler_dados(atual)),
                        "Documento depois da alteração:", "idVinculo")


def remover_um():
    id_vinculo = e.ler_inteiro("Id do vínculo que será removido", obrigatorio=True)
    atual = buscar(id_vinculo)
    if atual is None:
        print("   Nenhum vínculo com esse id.")
        return
    e.mostrar_documento(atual, "Vínculo:", "idVinculo")
    if not e.confirmar("\nConfirma a remoção?"):
        print("   Remoção cancelada.")
        return
    remover(id_vinculo)
    print(f"   Vínculo removido. Ainda existe? {'sim' if buscar(id_vinculo) else 'não'}")


def menu():
    menus.rodar("Vínculos (estudante x curso)", {
        "1": ("Cadastrar", cadastrar),
        "2": ("Listar todos", listar_todos),
        "3": ("Buscar por id", buscar_um),
        "4": ("Alterar", alterar),
        "5": ("Remover", remover_um),
    })
