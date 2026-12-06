"""
menus.py - Laço genérico dos menus, com o tratamento dos erros do banco.

Todos os menus do programa (principal, usuários, professores, turmas e
leciona) usam a função rodar() daqui.
"""
import psycopg

import bd


def rodar(titulo, opcoes, sair="Voltar", pausar=True):
    """Mostra as opções, executa a escolhida e repete até a pessoa escolher 0.

    'opcoes' é um dicionário: tecla -> (texto da opção, função a executar).
    """
    while True:
        print(f"\n===== {titulo} =====")
        for tecla, (texto, _) in opcoes.items():
            print(f"{tecla} - {texto}")
        print(f"0 - {sair}")
        escolha = input("Escolha: ").strip()
        if escolha == "0":
            return
        if escolha not in opcoes:
            print("Opção inválida.")
            continue
        try:
            opcoes[escolha][1]()
        except KeyboardInterrupt:
            print("\n   Operação cancelada (Ctrl+C).")
        except psycopg.OperationalError as erro:
            print(f"\nERRO de conexão com o banco: {erro}")
            print("   Confira se o lab da AWS está iniciado e tente de novo.")
            bd.fechar()
        except psycopg.Error as erro:
            print("\n" + bd.explicar_erro(erro))
            print("   Nenhuma alteração foi gravada (ROLLBACK).")
        if pausar:
            input("\nPressione Enter para continuar...")
