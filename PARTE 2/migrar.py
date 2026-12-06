"""
migrar.py - Cria o banco 'universidade' no MongoDB e copia para ele as linhas
ORIGINAIS do script SQL do professor (as 16 tabelas).

O que este programa faz:
  1. no PostgreSQL do RDS, abre uma transação e roda o script SQL num esquema
     temporário chamado universidade_original;
  2. lê as 16 tabelas desse esquema;
  3. desfaz a transação (ROLLBACK): o esquema temporário some, e o esquema
     universidade da Parte 1 (com o que vocês fizeram no CRUD) não é tocado;
  4. transforma cada linha num documento, recria as coleções no MongoDB
     (com validadores e índices) e grava os documentos;
  5. acerta os contadores, que fazem o papel das sequências (SERIAL).

Uso:  py migrar.py
"""
import os
import re
import sys
from datetime import datetime

import psycopg
from psycopg import sql
from pymongo import errors as erros

import conexao
import entrada as e
import esquema

SCRIPT = os.path.join(conexao.PASTA, "sql", "universidade-dump-corrigido.sql")

DESTINO = {
    "usuario": "usuarios", "professor": "professores", "departamento": "departamentos",
    "curso": "cursos", "estudante": "estudantes", "vinculo": "vinculos",
    "projeto": "projetos", "plano": "planos", "disciplina": "disciplinas",
    "semestre": "semestres", "sala": "salas", "horario": "horarios",
    "turma": "turmas", "leciona": "turmas.professores", "cursa": "turmas.alunos",
    "alocacao": "alocacoes",
}


def ler_tabelas_originais():
    texto = open(SCRIPT, encoding="utf-8").read()
    texto = re.sub(r"\buniversidade\b", "universidade_original", texto)
    dados = {}
    with conexao.postgres() as pg:
        with pg.transaction():
            with pg.cursor() as cur:
                cur.execute(texto)
                for tabela in DESTINO:
                    cur.execute(sql.SQL("SELECT * FROM {}").format(
                        sql.Identifier("universidade_original", tabela)))
                    dados[tabela] = cur.fetchall()
            raise psycopg.Rollback() 
    return dados


def cpf(valor):
    """NUMERIC(13) -> texto com os dígitos."""
    return None if valor is None else str(int(valor))


def data(valor):
    """DATE -> datetime (o tipo Date do MongoDB)."""
    return None if valor is None else datetime(valor.year, valor.month, valor.day)


def real(valor):
    """REAL guarda ~7 dígitos; sem isto, 4.1 chegaria como 4.099999904632568."""
    return None if valor is None else float(f"{valor:.7g}")


def montar_documentos(d):
    docs = {}
    docs["usuarios"] = [{
        "_id": cpf(u["cpf"]), "nome": u["nome"], "data_nascimento": data(u["data_nascimento"]),
        "email": u["email"], "telefone": u["telefone"], "login": u["login"], "senha": u["senha"],
    } for u in d["usuario"]]
    docs["professores"] = [{
        "_id": p["mat_professor"], "cpf": cpf(p["cpf"]), "departamento": p["departamento"],
        "formacao": p["formacao"], "data_admissao": data(p["data_admissao"]),
        "tipo_jornada_trabalho": p["tipo_jornada_trabalho"], "salario": p["salario"],
    } for p in d["professor"]]
    docs["departamentos"] = [{
        "_id": x["cod_depto"], "nome": x["nome"], "chefe": x["chefe"],
        "orcamento": real(x["orcamento"]), "comissal": x["comissal"],
    } for x in d["departamento"]]
    docs["cursos"] = [{
        "_id": c["idcurso"], "nome": c["nome"], "grau": c["grau"], "turno": c["turno"],
        "campus": c["campus"], "nivel": c["nivel"],
    } for c in d["curso"]]
    docs["estudantes"] = [{
        "_id": s["mat_estudante"], "cpf": cpf(s["cpf"]),
        "mc": None if s["mc"] is None else int(s["mc"]), "ano_ingresso": s["ano_ingresso"],
    } for s in d["estudante"]]
    docs["vinculos"] = [{
        "_id": v["idvinculo"], "mat_estudante": v["mat_estudante"], "curso": v["curso"],
        "data_entrada": data(v["data_entrada"]), "status": v["status"],
        "data_saida": data(v["data_saida"]),
    } for v in d["vinculo"]]
    docs["projetos"] = [{"_id": p["id_projeto"], "descricao": p["descricao"]} for p in d["projeto"]]
    docs["planos"] = [{
        "id_projeto": p["id_projeto"], "mat_professor": p["mat_professor"],
        "mat_estudante": p["mat_estudante"], "ano": p["ano"],
    } for p in d["plano"]]
    docs["disciplinas"] = [{
        "_id": x["cod_disc"], "nome": x["nome"], "pre_req": x["pre_req"],
        "creditos": x["creditos"], "depto_responsavel": x["depto_responsavel"],
    } for x in d["disciplina"]]
    docs["semestres"] = [{
        "ano": s["ano"], "semestre": s["semestre"],
        "data_inicio": data(s["data_inicio"]), "data_fom": data(s["data_fom"]),
    } for s in d["semestre"]]
    docs["salas"] = [{"_id": s["id_sala"], "descricao": s["descricao"]} for s in d["sala"]]
    docs["horarios"] = [{"_id": h["id_horario"], "dia": h["dia"], "slot": h["slot"]}
                        for h in d["horario"]]

    professores, alunos = {}, {}
    for linha in sorted(d["leciona"], key=lambda r: r["mat_professor"]):
        professores.setdefault(linha["id_turma"], []).append(linha["mat_professor"])
    for linha in sorted(d["cursa"], key=lambda r: r["mat_estudante"]):
        alunos.setdefault(linha["id_turma"], []).append(
            {"mat_estudante": linha["mat_estudante"], "nota": real(linha["nota"])})
    docs["turmas"] = [{
        "_id": t["id_turma"], "cod_disc": t["cod_disc"], "numero": t["numero"],
        "ano": t["ano"], "semestre": t["semestre"],
        "professores": professores.get(t["id_turma"], []),
        "alunos": alunos.get(t["id_turma"], []),
    } for t in d["turma"]]
    docs["alocacoes"] = [{
        "id_turma": a["id_turma"], "id_horario": a["id_horario"], "id_sala": a["id_sala"],
    } for a in d["alocacao"]]
    return docs


def contadores(docs):
    """O próximo id de cada sequência continua depois do maior id migrado."""
    maior = {nome: max((doc["_id"] for doc in docs[nome]), default=0)
             for nome in ("cursos", "vinculos", "turmas", "salas", "horarios")}
    return [{"_id": nome, "valor": valor} for nome, valor in maior.items()]


def resumo(db, dados):
    itens = next(db.turmas.aggregate([{"$group": {
        "_id": None,
        "professores": {"$sum": {"$size": "$professores"}},
        "alunos": {"$sum": {"$size": "$alunos"}}}}]), {"professores": 0, "alunos": 0})
    linhas = []
    for tabela, destino in DESTINO.items():
        if destino == "turmas.professores":
            quantidade = itens["professores"]
        elif destino == "turmas.alunos":
            quantidade = itens["alunos"]
        else:
            quantidade = db[destino].count_documents({})
        linhas.append({"tabela (PostgreSQL)": tabela, "linhas": len(dados[tabela]),
                       "destino (MongoDB)": destino, "documentos/itens": quantidade,
                       "confere": "sim" if quantidade == len(dados[tabela]) else "NÃO"})
    e.mostrar_tabela(linhas)


def main():
    print("Esta migração APAGA e recria o banco 'universidade' no MongoDB e copia")
    print("para ele as linhas originais do script SQL. O PostgreSQL não é alterado.")
    if not e.confirmar("Continuar?"):
        print("Migração cancelada.")
        return
    try:
        print("\n1/3 Lendo o script SQL no PostgreSQL (esquema temporário, desfeito no final)...")
        dados = ler_tabelas_originais()
        docs = montar_documentos(dados)
        print("2/3 Recriando as coleções no MongoDB, com validadores e índices...")
        db = conexao.mongo()
        esquema.criar_colecoes(db)
        print("3/3 Gravando os documentos...")
        for nome, lista in docs.items():
            if lista:
                db[nome].insert_many(lista)
        db[esquema.CONTADORES].insert_many(contadores(docs))
    except psycopg.OperationalError as erro:
        print(f"\nERRO ao conectar no PostgreSQL: {erro}")
        print("Confira os dados PG_ do .env e se o lab da AWS está iniciado.")
        sys.exit(1)
    except erros.BulkWriteError as erro:
        print("\nERRO: um documento foi recusado pelo validador:")
        print(erro.details["writeErrors"][0])
        sys.exit(1)
    except erros.PyMongoError as erro:
        import regras
        print("\n" + regras.explicar_erro(erro))
        sys.exit(1)

    print("\nMigração concluída. Conferência tabela por tabela:")
    resumo(db, dados)
    conexao.fechar()


if __name__ == "__main__":
    main()
