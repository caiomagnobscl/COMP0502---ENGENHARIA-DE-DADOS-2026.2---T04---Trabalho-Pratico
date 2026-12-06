"""
baixar_dados.py - Baixa os arquivos CSV do portal dados.ufs.br (grupo Ensino)
para a pasta hop/dados, com os nomes que os pipelines esperam.

Como usar (no terminal, dentro da pasta do projeto):   py baixar_dados.py
Não precisa instalar nada: usa só a biblioteca padrão do Python.
"""
import sys
import urllib.request
from pathlib import Path

PASTA = Path(__file__).parent / "hop" / "dados"
BASE = "https://dados.ufs.br/dataset"

ARQUIVOS = [
    f"{BASE}/unidades_academicas/resource/uni-csv-unidades-academicas-da-ufs/download/"
    "uni-csv-unidades-academicas-da-ufs.csv",
    f"{BASE}/componentes_curriculares/resource/com-csv-componentes-curriculares-da-ufs/download/"
    "com-csv-componentes-curriculares-da-ufs.csv",
    f"{BASE}/docentes/resource/doc-csv-docentes-da-ufs/download/doc-csv-docentes-da-ufs.csv",
] + [
    f"{BASE}/turmas/resource/tur-csv-turmas-de-{ano}/download/tur-csv-turmas-de-{ano}.csv"
    for ano in range(2020, 2027)
]


def main():
    PASTA.mkdir(parents=True, exist_ok=True)
    falhas = 0
    for url in ARQUIVOS:
        destino = PASTA / url.rsplit("/", 1)[1]
        print(f"Baixando {destino.name} ...", end=" ", flush=True)
        try:
            with urllib.request.urlopen(url, timeout=120) as resposta:
                dados = resposta.read()
            destino.write_bytes(dados)
            linhas = dados.count(b"\n")
            print(f"ok ({len(dados) / 1_000_000:.1f} MB, ~{linhas} linhas)")
        except Exception as erro: 
            falhas += 1
            print(f"FALHOU: {erro}")
    if falhas:
        print(f"\n{falhas} arquivo(s) não baixaram. Tente de novo ou baixe pelo navegador"
              " (os links estão no README) e salve na pasta hop/dados.")
        sys.exit(1)
    print(f"\nPronto: {len(ARQUIVOS)} arquivos em {PASTA}")


if __name__ == "__main__":
    main()
