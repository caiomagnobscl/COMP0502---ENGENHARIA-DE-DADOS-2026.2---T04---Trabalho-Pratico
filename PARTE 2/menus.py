"""
menus.py - Laço genérico dos menus, com o tratamento dos erros.
"""
from pymongo import errors as erros

import conexao
import regras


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
        except (regras.ErroDeRegra, erros.PyMongoError) as erro:
            print("\n" + regras.explicar_erro(erro))
            if isinstance(erro, (erros.ServerSelectionTimeoutError, erros.ConnectionFailure)):
                conexao.fechar()
            else:
                print("   A operação foi recusada; o documento não foi gravado.")
        if pausar:
            input("\nPressione Enter para continuar...")
