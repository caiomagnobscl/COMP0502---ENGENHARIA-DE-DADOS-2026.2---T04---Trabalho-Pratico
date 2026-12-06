"""
main.py - Programa principal da Parte 2 do trabalho prático:
CRUD de usuários, estudantes, vínculos e cursos no MongoDB (EC2).

Antes da primeira vez, rode a migração:   py migrar.py
Para usar o CRUD:                         py main.py
"""
import sys

from pymongo import errors as erros

import conexao
import curso
import entrada as e
import esquema
import estudante
import menus
import regras
import usuario
import vinculo


def resumo_do_banco():
    """Mostra as coleções, de que tabela vieram e quantos documentos têm."""
    db = conexao.mongo()
    print(f"\n== Coleções do banco '{db.name}' ==")
    linhas = []
    for nome, info in esquema.COLECOES.items():
        opcoes = db[nome].options()
        linhas.append({"coleção": nome, "tabela(s) de origem": info["tabelas"],
                       "documentos": db[nome].count_documents({}),
                       "validador": "sim" if "validator" in opcoes else "NÃO",
                       "índices únicos": len(info["indices"])})
    e.mostrar_tabela(linhas)
    itens = next(db.turmas.aggregate([{"$group": {
        "_id": None,
        "leciona": {"$sum": {"$size": "$professores"}},
        "cursa": {"$sum": {"$size": "$alunos"}}}}]), {"leciona": 0, "cursa": 0})
    print(f"   Dentro de turmas: {itens['leciona']} itens de leciona e {itens['cursa']} de cursa.")
    input("\nPressione Enter para continuar...")


def integridade():
    """Procura referências quebradas (o papel que a chave estrangeira teria)."""
    print("\n== Integridade referencial ==")
    resultado = regras.verificar_integridade()
    e.mostrar_tabela(resultado)
    total = sum(r["quebradas"] for r in resultado)
    print("   Nenhuma referência quebrada." if total == 0
          else f"   ATENÇÃO: {total} referência(s) quebrada(s).")
    input("\nPressione Enter para continuar...")


def main():
    print("Conectando ao MongoDB...")
    try:
        db = conexao.mongo()
        db.command("ping")
        colecoes = set(db.list_collection_names())
    except erros.PyMongoError as erro:
        print(regras.explicar_erro(erro))
        sys.exit(1)
    print(f"Conectado ao banco '{db.name}'.")
    faltando = [nome for nome in esquema.COLECOES if nome not in colecoes]
    if faltando:
        print("As coleções ainda não existem. Rode antes a migração:  py migrar.py")
        sys.exit(1)

    try:
        menus.rodar("CRUD Universidade - Parte 2 (MongoDB)", {
            "1": ("Usuários", usuario.menu),
            "2": ("Estudantes", estudante.menu),
            "3": ("Vínculos (estudante x curso)", vinculo.menu),
            "4": ("Cursos", curso.menu),
            "5": ("Resumo do banco (todas as coleções)", resumo_do_banco),
            "6": ("Verificar integridade referencial", integridade),
        }, sair="Sair", pausar=False)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        conexao.fechar()
    print("Até logo!")


if __name__ == "__main__":
    main()
