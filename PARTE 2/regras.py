"""
regras.py - O que o MongoDB não garante sozinho, e as mensagens de erro.

O MongoDB não tem chave estrangeira. Por isso, o programa faz o papel dela:
  - antes de gravar, confere se o valor referenciado existe (exigir_referencia);
  - ao remover ou alterar uma chave, aplica a mesma ação do PostgreSQL
    (SET NULL ou CASCADE) nas coleções que apontam para ela;
  - verificar_integridade() procura referências quebradas no banco inteiro.
Também imita o SERIAL do PostgreSQL com a coleção 'contadores'.

Observação: o MongoDB de vocês é "standalone" (um servidor só), e nesse tipo de
instalação não há transações com vários documentos. Cada documento é gravado
de forma atômica, mas uma operação em várias coleções acontece em passos.
"""
import re

from pymongo import ReturnDocument
from pymongo import errors as erros

import conexao
import esquema


class ErroDeRegra(Exception):
    """Operação recusada por uma regra do esquema (ex.: chave estrangeira)."""


def exigir_referencia(colecao, valor, campo):
    """Chave estrangeira: 'valor' precisa existir como _id em 'colecao' (ou ser nulo)."""
    if valor is None:
        return
    if conexao.mongo()[colecao].count_documents({"_id": valor}, limit=1) == 0:
        raise ErroDeRegra(f"Chave estrangeira violada: {campo} = {valor!r} não existe"
                          f" na coleção {colecao}.")


def proximo_id(nome):
    """Imita uma sequência (SERIAL): soma 1 no contador e devolve o novo valor."""
    doc = conexao.mongo()[esquema.CONTADORES].find_one_and_update(
        {"_id": nome}, {"$inc": {"valor": 1}},
        upsert=True, return_document=ReturnDocument.AFTER)
    return doc["valor"]


def verificar_integridade():
    """Conta, para cada chave estrangeira, as referências que não existem."""
    db = conexao.mongo()
    resultado = []
    for fk in esquema.CHAVES_ESTRANGEIRAS:
        etapas = [{"$unwind": "$" + fk["lista"]}] if fk.get("lista") else []
        etapas += [
            {"$match": {fk["campo"]: {"$ne": None}}},
            {"$lookup": {"from": fk["referencia"], "localField": fk["campo"],
                         "foreignField": "_id", "as": "achou"}},
            {"$match": {"achou": {"$size": 0}}},
            {"$count": "n"},
        ]
        quebradas = next(db[fk["colecao"]].aggregate(etapas), {"n": 0})["n"]
        resultado.append({"coleção": fk["colecao"], "campo": fk["campo"],
                          "aponta para": fk["referencia"], "ao remover": fk["ao_remover"],
                          "quebradas": quebradas})
    etapas = [
        {"$match": {"ano": {"$ne": None}, "semestre": {"$ne": None}}},
        {"$lookup": {"from": "semestres", "let": {"a": "$ano", "s": "$semestre"},
                     "pipeline": [{"$match": {"$expr": {"$and": [
                         {"$eq": ["$ano", "$$a"]}, {"$eq": ["$semestre", "$$s"]}]}}}],
                     "as": "achou"}},
        {"$match": {"achou": {"$size": 0}}},
        {"$count": "n"},
    ]
    quebradas = next(db.turmas.aggregate(etapas), {"n": 0})["n"]
    resultado.append({"coleção": "turmas", "campo": "(ano, semestre)", "aponta para": "semestres",
                      "ao remover": "NO ACTION", "quebradas": quebradas})
    return resultado


def _motivos_da_validacao(info):
    """Lê o 'errInfo' que o MongoDB devolve quando o validador recusa um documento."""
    motivos = []

    def visitar(no, campo=None):
        if isinstance(no, dict):
            campo = no.get("propertyName", campo)
            if no.get("missingProperties"):
                motivos.append("campo obrigatório ausente: " + ", ".join(no["missingProperties"]))
            if no.get("operatorName") == "additionalProperties" and no.get("additionalProperties"):
                motivos.append("campo que não existe na tabela: " + ", ".join(no["additionalProperties"]))
            if "reason" in no and campo:
                valor = ""
                if "consideredValue" in no:
                    valor = repr(no["consideredValue"])
                    valor = f" (valor: {valor[:60] + '...' if len(valor) > 60 else valor})"
                motivos.append(f"{campo}: {no['reason']}{valor}")
            for filho in no.values():
                visitar(filho, campo)
        elif isinstance(no, list):
            for filho in no:
                visitar(filho, campo)

    visitar(info.get("details", {}))
    return list(dict.fromkeys(motivos)) or ["(o MongoDB não detalhou o motivo)"]


def explicar_erro(erro):
    """Monta a mensagem para um erro do programa ou do MongoDB."""
    if isinstance(erro, ErroDeRegra):
        return f"ERRO: {erro}"
    if isinstance(erro, erros.DuplicateKeyError):
        detalhes = erro.details or {}
        indice = re.search(r"index: (\S+)", detalhes.get("errmsg", str(erro)))
        return ("ERRO: já existe um documento com esse valor (chave primária ou UNIQUE).\n"
                f"   Índice: {indice.group(1) if indice else '?'}\n"
                f"   Valor repetido: {detalhes.get('keyValue')}")
    if isinstance(erro, erros.WriteError) and erro.code == 121:
        motivos = _motivos_da_validacao((erro.details or {}).get("errInfo", {}))
        return ("ERRO: o documento não passou no validador $jsonSchema da coleção:\n"
                + "\n".join(f"   - {m}" for m in motivos))
    if isinstance(erro, (erros.ServerSelectionTimeoutError, erros.ConnectionFailure)):
        return ("ERRO: não foi possível falar com o MongoDB. Confira se a EC2 está ligada,"
                " o IP no .env e a porta 27017 no security group.")
    if isinstance(erro, erros.OperationFailure) and erro.code == 18:
        return "ERRO: usuário ou senha do MongoDB incorretos (confira o .env)."
    return f"ERRO do MongoDB: {erro}"
