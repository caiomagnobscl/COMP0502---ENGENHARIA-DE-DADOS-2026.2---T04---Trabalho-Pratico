import os
from contextlib import contextmanager

import psycopg
from dotenv import load_dotenv
from psycopg import errors, sql
from psycopg.rows import dict_row

PASTA = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(PASTA, ".env"))

_conexao = None  


def conectar():
    """Abre a conexão com o banco (só na primeira vez) e a devolve."""
    global _conexao
    if _conexao is None or _conexao.closed:
        _conexao = psycopg.connect(
            host=os.getenv("PG_HOST"),
            port=os.getenv("PG_PORT", "5432"),
            dbname=os.getenv("PG_DB", "postgres"),
            user=os.getenv("PG_USER"),
            password=os.getenv("PG_PASSWORD"),
            connect_timeout=10,
            gssencmode="disable",
            autocommit=True,
            row_factory=dict_row,
        )
    return _conexao


def fechar():
    """Fecha a conexão (ao sair do programa ou quando ela cai)."""
    global _conexao
    if _conexao is not None and not _conexao.closed:
        _conexao.close()
    _conexao = None


def consultar(comando, parametros=None):
    """Executa um SELECT e devolve a lista de linhas encontradas."""
    with conectar().cursor() as cur:
        cur.execute(comando, parametros)
        return cur.fetchall()


def consultar_um(comando, parametros=None):
    """Executa um SELECT e devolve só a primeira linha (ou None)."""
    linhas = consultar(comando, parametros)
    return linhas[0] if linhas else None


@contextmanager
def transacao():
    """Abre uma transação. Uso:

        with bd.transacao() as cur:
            cur.execute("INSERT ...")
            cur.execute("UPDATE ...")

    Se todos os comandos do bloco derem certo, o PostgreSQL recebe COMMIT
    no final. Se qualquer um der erro, recebe ROLLBACK e nada é gravado.
    """
    conexao = conectar()
    with conexao.transaction():
        with conexao.cursor() as cur:
            yield cur


def valores_enum(tipo):
    """Lê do próprio banco os valores aceitos por um tipo ENUM."""
    comando = sql.SQL("SELECT unnest(enum_range(NULL::{}))::text AS valor").format(
        sql.Identifier("universidade", tipo))
    return [linha["valor"] for linha in consultar(comando)]


MENSAGENS = [
    (errors.UniqueViolation,
     "Já existe um registro com esse valor (chave primária ou UNIQUE)."),
    (errors.ForeignKeyViolation,
     "Chave estrangeira violada: o valor informado não existe na tabela "
     "referenciada."),
    (errors.NotNullViolation,
     "Um campo obrigatório (NOT NULL) ficaria vazio."),
    (errors.CheckViolation,
     "Um valor não respeita uma restrição CHECK da tabela."),
    (errors.InvalidTextRepresentation,
     "Valor inválido para o tipo do campo (por exemplo, fora da lista de um ENUM)."),
    (errors.StringDataRightTruncation,
     "Texto maior do que o tamanho máximo do campo."),
    (errors.NumericValueOutOfRange,
     "Número maior do que o campo aceita."),
]


def explicar_erro(erro):
    """Monta uma mensagem em português para um erro devolvido pelo PostgreSQL."""
    explicacao = "O banco recusou a operação."
    for classe, texto in MENSAGENS:
        if isinstance(erro, classe):
            explicacao = texto
            break
    linhas = [f"ERRO: {explicacao}"]
    diag = getattr(erro, "diag", None)
    if diag is not None and diag.message_primary:
        linhas.append(f"   Mensagem do PostgreSQL: {diag.message_primary}")
        if diag.message_detail:
            linhas.append(f"   Detalhe: {diag.message_detail}")
    else:
        linhas.append(f"   {erro}")
    return "\n".join(linhas)
