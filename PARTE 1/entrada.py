
import getpass
from datetime import date, datetime
from decimal import Decimal

NOVO = object()


def formatar(valor):
    """Converte um valor vindo do banco em texto para mostrar na tela."""
    if valor is None:
        return ""
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, (list, tuple)):
        return ", ".join(formatar(v) for v in valor)
    if isinstance(valor, Decimal):
        return str(int(valor)) if valor == valor.to_integral_value() else str(valor)
    if isinstance(valor, float):
        return f"{valor:.2f}"
    return str(valor)


def _ler(rotulo, converter, obrigatorio, atual, oculto=False):
    """Base de todas as leituras: mostra a pergunta, valida e converte."""
    if atual is NOVO:
        dica = "" if obrigatorio else " (Enter = deixar em branco)"
    else:
        mostrado = ("****" if atual else "vazio") if oculto else (formatar(atual) or "vazio")
        dica = f" [atual: {mostrado}] (Enter = manter"
        dica += ")" if obrigatorio else "; - = apagar)"
    while True:
        pergunta = f"{rotulo}{dica}: "
        bruto = (getpass.getpass(pergunta) if oculto else input(pergunta)).strip()
        if bruto == "":
            if atual is not NOVO:
                return atual
            if not obrigatorio:
                return None
            print("   Este campo é obrigatório.")
            continue
        if bruto == "-" and atual is not NOVO and not obrigatorio:
            return None
        try:
            return converter(bruto)
        except ValueError as erro:
            print(f"   {erro}")


def ler_texto(rotulo, obrigatorio=False, maximo=None, atual=NOVO, oculto=False,
              maiusculas=False):
    """Lê um texto. 'maximo' é o tamanho do VARCHAR no banco."""
    def converter(bruto):
        if maximo and len(bruto) > maximo:
            raise ValueError(f"Use no máximo {maximo} caracteres.")
        return bruto.upper() if maiusculas else bruto
    return _ler(rotulo, converter, obrigatorio, atual, oculto)


def ler_inteiro(rotulo, obrigatorio=False, atual=NOVO, minimo=None, maximo=None):
    """Lê um número inteiro, opcionalmente dentro de uma faixa."""
    def converter(bruto):
        try:
            numero = int(bruto)
        except ValueError:
            raise ValueError("Digite um número inteiro.") from None
        if (minimo is not None and numero < minimo) or (maximo is not None and numero > maximo):
            raise ValueError(f"Digite um número entre {minimo} e {maximo}.")
        return numero
    return _ler(rotulo, converter, obrigatorio, atual)


def ler_decimal(rotulo, obrigatorio=False, atual=NOVO):
    """Lê um número com casas decimais (aceita vírgula ou ponto)."""
    def converter(bruto):
        try:
            return float(bruto.replace(",", "."))
        except ValueError:
            raise ValueError("Digite um número, por exemplo 2500,50.") from None
    return _ler(rotulo, converter, obrigatorio, atual)


def ler_data(rotulo, obrigatorio=False, atual=NOVO):
    """Lê uma data no formato dd/mm/aaaa."""
    def converter(bruto):
        try:
            return datetime.strptime(bruto, "%d/%m/%Y").date()
        except ValueError:
            raise ValueError("Use o formato dd/mm/aaaa, por exemplo 05/03/1980.") from None
    return _ler(rotulo, converter, obrigatorio, atual)


def ler_cpf(rotulo="CPF", obrigatorio=True, atual=NOVO):
    """Lê um CPF (aceita pontos e traço) e devolve só os números."""
    def converter(bruto):
        digitos = bruto.replace(".", "").replace("-", "").replace(" ", "")
        if not digitos.isdigit() or len(digitos) > 13:
            raise ValueError("Digite só números (até 13 dígitos).")
        return int(digitos)
    return _ler(rotulo, converter, obrigatorio, atual)


def ler_lista(rotulo, atual=NOVO):
    """Lê vários valores separados por vírgula (ex.: e-mails) e devolve uma lista."""
    def converter(bruto):
        itens = [item.strip() for item in bruto.split(",") if item.strip()]
        return itens or None
    return _ler(f"{rotulo} (separe por vírgula)", converter, False, atual)


def escolher(rotulo, opcoes, obrigatorio=False, atual=NOVO):
    """Mostra uma lista numerada (ex.: valores de um ENUM) e lê a escolha."""
    print(f"{rotulo}:")
    for numero, opcao in enumerate(opcoes, start=1):
        print(f"   {numero} - {opcao}")

    def converter(bruto):
        if bruto.isdigit() and 1 <= int(bruto) <= len(opcoes):
            return opcoes[int(bruto) - 1]
        raise ValueError(f"Digite um número de 1 a {len(opcoes)}.")
    return _ler("   Número da opção", converter, obrigatorio, atual)


def confirmar(pergunta):
    """Pergunta sim ou não."""
    return input(f"{pergunta} (s/n): ").strip().lower() in ("s", "sim")


def mostrar_tabela(linhas, colunas=None):
    """Mostra uma lista de linhas (dicionários) em forma de tabela."""
    if not linhas:
        print("   (nenhum registro)")
        return
    colunas = colunas or list(linhas[0].keys())
    textos = [[formatar(linha[c]) for c in colunas] for linha in linhas]
    larguras = [max([len(c)] + [len(t[i]) for t in textos]) for i, c in enumerate(colunas)]
    print("   " + " | ".join(c.ljust(l) for c, l in zip(colunas, larguras)))
    print("   " + "-+-".join("-" * l for l in larguras))
    for t in textos:
        print("   " + " | ".join(v.ljust(l) for v, l in zip(t, larguras)))
    print(f"   ({len(linhas)} registro(s))")


def mostrar_registro(linha, titulo=None, ocultar=()):
    """Mostra um único registro, um campo por linha."""
    if titulo:
        print(f"\n{titulo}")
    for campo, valor in linha.items():
        if campo not in ocultar:
            print(f"   {campo}: {formatar(valor)}")
