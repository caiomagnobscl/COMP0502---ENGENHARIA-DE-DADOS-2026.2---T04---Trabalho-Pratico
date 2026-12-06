"""
main.py - Programa principal da Parte 1 do trabalho prático:
CRUD das tabelas usuario, professor, turma e leciona no PostgreSQL (RDS).

Para rodar, abra o terminal nesta pasta e digite:   py main.py
"""
import sys

import psycopg
from psycopg import sql

import bd
import entrada as e
import leciona
import menus
import professor
import turma
import usuario


def resumo_do_banco():
    """Mostra todas as tabelas do esquema e quantas linhas cada uma tem."""
    print("\n== Tabelas do esquema universidade ==")
    tabelas = bd.consultar("""
        SELECT table_name AS tabela FROM information_schema.tables
         WHERE table_schema = 'universidade' AND table_type = 'BASE TABLE'
         ORDER BY table_name""")
    linhas = []
    for t in tabelas:
        comando = sql.SQL("SELECT count(*) AS n FROM {}").format(
            sql.Identifier("universidade", t["tabela"]))
        linhas.append({"tabela": t["tabela"], "linhas": bd.consultar_um(comando)["n"]})
    e.mostrar_tabela(linhas)
    if len(linhas) != 16:
        print(f"   Atenção: o esquema deveria ter 16 tabelas, mas tem {len(linhas)}.")
    input("\nPressione Enter para continuar...")


def main():
    print("Conectando ao banco...")
    try:
        bd.conectar()
    except psycopg.OperationalError as erro:
        print("\nNão foi possível conectar ao PostgreSQL:")
        print(f"   {erro}")
        print("Confira: 1) se o lab da AWS está iniciado; 2) os dados do arquivo .env;"
              " 3) se a porta 5432 está liberada no security group do RDS.")
        sys.exit(1)

    info = bd.consultar_um("SELECT current_database() AS banco, current_user AS usuario")
    print(f"Conectado ao banco '{info['banco']}' como '{info['usuario']}'.")
    if bd.consultar_um("""SELECT 1 AS ok FROM information_schema.schemata
                           WHERE schema_name = 'universidade'""") is None:
        print("O esquema 'universidade' não existe neste banco.")
        print("Rode antes o script sql/universidade-dump-corrigido.sql (veja o README).")
        sys.exit(1)

    try:
        menus.rodar("CRUD Universidade - Parte 1", {
            "1": ("Usuários", usuario.menu),
            "2": ("Professores", professor.menu),
            "3": ("Turmas", turma.menu),
            "4": ("Leciona (professor x turma)", leciona.menu),
            "5": ("Resumo do banco (todas as tabelas)", resumo_do_banco),
        }, sair="Sair", pausar=False)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        bd.fechar()
    print("Até logo!")


if __name__ == "__main__":
    main()
