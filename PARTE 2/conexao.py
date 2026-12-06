"""
conexao.py - Conexões usadas na Parte 2.

  mongo()    -> o banco 'universidade' no MongoDB da EC2 (usado pelo CRUD);
  postgres() -> o PostgreSQL do RDS (usado só pela migração, migrar.py).

Endereços, usuários e senhas ficam no arquivo .env, fora do código.
"""
import os

from dotenv import load_dotenv
from pymongo import MongoClient

PASTA = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(PASTA, ".env"))

_cliente = None  


def mongo():
    """Devolve o banco do MongoDB (o nome vem de MONGO_DB no .env)."""
    global _cliente
    if _cliente is None:
        _cliente = MongoClient(
            host=os.getenv("MONGO_HOST"),
            port=int(os.getenv("MONGO_PORT", "27017")),
            username=os.getenv("MONGO_USER"),
            password=os.getenv("MONGO_PASSWORD"),
            authSource="admin",            
            serverSelectionTimeoutMS=8000,  
        )
    return _cliente[os.getenv("MONGO_DB", "universidade")]


def fechar():
    global _cliente
    if _cliente is not None:
        _cliente.close()
    _cliente = None


def postgres():
    """Abre uma conexão com o PostgreSQL do RDS (mesmos dados da Parte 1)."""
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(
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
