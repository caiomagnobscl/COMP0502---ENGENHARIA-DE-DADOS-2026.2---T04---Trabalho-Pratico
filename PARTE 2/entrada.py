"""
entrada.py - Funções para ler dados do teclado e mostrar resultados na tela.

Igual ao da Parte 1, com duas diferenças por causa do MongoDB:
datas viram datetime (o tipo Date do BSON) e o CPF é guardado como texto.
Nas alterações, Enter mantém o valor atual e "-" apaga o campo (grava null).
"""
import getpass
from datetime import date, datetime

NOVO = object()  


def formatar(valor):
    """Converte um valor vindo do banco em texto para mostrar na tela."""
    if valor is None:
        return ""
    if isinstance(valor, (datetime, date)):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, (list, tuple)):
        return ", ".join(formatar(v) for v in valor)
    if isinstance(valor, float):
        return f"{valor:.2f}"
    return str(valor)


def _ler(rotulo, converter, obrigatorio, atual, oculto=False):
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


def ler_texto(rotulo, obrigatorio=False, maximo=None, atual=NOVO, maiusculas=False,
              oculto=False):
    def converter(bruto):
        if maximo and len(bruto) > maximo:
            raise ValueError(f"Use no máximo {maximo} caracteres.")
        return bruto.upper() if maiusculas else bruto
    return _ler(rotulo, converter, obrigatorio, atual, oculto)


def ler_inteiro(rotulo, obrigatorio=False, atual=NOVO, minimo=None, maximo=None):
    def converter(bruto):
        try:
            numero = int(bruto)
        except ValueError:
            raise ValueError("Digite um número inteiro.") from None
        if (minimo is not None and numero < minimo) or (maximo is not None and numero > maximo):
            raise ValueError(f"Digite um número entre {minimo} e {maximo}.")
        return numero
    return _ler(rotulo, converter, obrigatorio, atual)


def ler_data(rotulo, obrigatorio=False, atual=NOVO):
    """Lê dd/mm/aaaa e devolve um datetime (o MongoDB guarda datas assim)."""
    def converter(bruto):
        try:
            return datetime.strptime(bruto, "%d/%m/%Y")
        except ValueError:
            raise ValueError("Use o formato dd/mm/aaaa, por exemplo 05/03/1980.") from None
    return _ler(rotulo, converter, obrigatorio, atual)


def ler_cpf(rotulo="CPF", obrigatorio=True, atual=NOVO):
    """Lê um CPF (aceita pontos e traço) e devolve só os números, como texto."""
    def converter(bruto):
        digitos = bruto.replace(".", "").replace("-", "").replace(" ", "")
        if not digitos.isdigit() or len(digitos) > 13:
            raise ValueError("Digite só números (até 13 dígitos).")
        return str(int(digitos))  # igual ao PostgreSQL (NUMERIC), sem zeros à esquerda
    return _ler(rotulo, converter, obrigatorio, atual)


def ler_lista(rotulo, atual=NOVO):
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
    return input(f"{pergunta} (s/n): ").strip().lower() in ("s", "sim")


def mostrar_tabela(linhas, colunas=None):
    """Mostra uma lista de dicionários em forma de tabela."""
    if not linhas:
        print("   (nenhum registro)")
        return
    colunas = colunas or list(linhas[0].keys())
    textos = [[formatar(linha.get(c)) for c in colunas] for linha in linhas]
    larguras = [max([len(c)] + [len(t[i]) for t in textos]) for i, c in enumerate(colunas)]
    print("   " + " | ".join(c.ljust(l) for c, l in zip(colunas, larguras)))
    print("   " + "-+-".join("-" * l for l in larguras))
    for t in textos:
        print("   " + " | ".join(v.ljust(l) for v, l in zip(t, larguras)))
    print(f"   ({len(linhas)} registro(s))")


def mostrar_documento(doc, titulo=None, nome_id="_id", ocultar=()):
    """Mostra um documento, um campo por linha. 'nome_id' explica o que é o _id."""
    if titulo:
        print(f"\n{titulo}")
    for campo, valor in doc.items():
        if campo in ocultar:
            continue
        rotulo = f"{nome_id} (_id)" if campo == "_id" else campo
        print(f"   {rotulo}: {formatar(valor)}")
