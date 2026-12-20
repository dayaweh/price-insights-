"""Leitura do arquivo enviado (CSV ou Excel)."""

import csv
import io
import unicodedata
from pathlib import Path

import pandas as pd

COLUNAS_OBRIGATORIAS = ["data", "produto", "categoria", "preco"]


class ErroDeArquivo(Exception):
    """Problema no arquivo, com uma mensagem que pode ser mostrada ao usuário."""


def ler_arquivo(arquivo, nome=None):
    """Lê um CSV ou Excel e devolve uma tabela com as colunas obrigatórias.

    `arquivo` pode ser um caminho no disco ou um arquivo já aberto, como o
    que o Streamlit entrega no upload.
    """
    if isinstance(arquivo, (str, Path)):
        nome = nome or str(arquivo)
        conteudo = Path(arquivo).read_bytes()
    else:
        nome = nome or arquivo.name
        conteudo = arquivo.getvalue()

    extensao = Path(nome).suffix.lower()
    if extensao == ".csv":
        tabela = _ler_csv(conteudo)
    elif extensao == ".xlsx":
        tabela = _ler_excel(conteudo)
    else:
        raise ErroDeArquivo("Formato não aceito. Envie um arquivo .csv ou .xlsx.")

    return _padronizar_colunas(tabela)


def _ler_csv(conteudo):
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        # O Excel em português costuma salvar CSV nesta codificação.
        texto = conteudo.decode("cp1252", errors="replace")

    texto = texto.lstrip()
    if not texto:
        raise ErroDeArquivo("O arquivo está vazio.")

    cabecalho = texto.splitlines()[0]
    separador = ";" if cabecalho.count(";") > cabecalho.count(",") else ","
    _conferir_quantidade_de_campos(texto, separador)

    try:
        # dtype=str: nada é convertido aqui; quem interpreta é a limpeza.
        # index_col=False: um separador sobrando no fim não desloca as colunas.
        return pd.read_csv(
            io.StringIO(texto), sep=separador, dtype=str, index_col=False
        )
    except pd.errors.ParserError as erro:
        raise ErroDeArquivo(f"Não consegui ler o CSV: {erro}") from erro


def _conferir_quantidade_de_campos(texto, separador):
    """Recusa linhas com dados além das colunas do cabeçalho.

    Sem isso o pandas cortaria o excesso em silêncio: "10,90" sem aspas em um
    CSV separado por vírgulas viraria o preço 10.
    """
    linhas = csv.reader(io.StringIO(texto), delimiter=separador)
    colunas = len(next(linhas))
    for numero, campos in enumerate(linhas, start=2):
        if any(campo.strip() for campo in campos[colunas:]):
            raise ErroDeArquivo(
                f"A linha {numero} tem mais campos que o cabeçalho. "
                "Confira se valores com o separador estão entre aspas."
            )


def _ler_excel(conteudo):
    try:
        return pd.read_excel(io.BytesIO(conteudo), dtype=object)
    except Exception as erro:
        # A biblioteca de Excel lança vários tipos de erro para arquivo corrompido.
        raise ErroDeArquivo(f"Não consegui ler o Excel: {erro}") from erro


def _normalizar_nome_coluna(nome):
    """Transforma ' Preço ' em 'preco'."""
    sem_acentos = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore")
    return sem_acentos.decode().strip().lower()


def _padronizar_colunas(tabela):
    tabela = tabela.rename(columns=_normalizar_nome_coluna)

    faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in tabela.columns]
    if faltando:
        raise ErroDeArquivo(f"Colunas ausentes no arquivo: {', '.join(faltando)}.")

    repetidas = [c for c in COLUNAS_OBRIGATORIAS if list(tabela.columns).count(c) > 1]
    if repetidas:
        raise ErroDeArquivo(f"Colunas repetidas no arquivo: {', '.join(repetidas)}.")

    return tabela[COLUNAS_OBRIGATORIAS]
