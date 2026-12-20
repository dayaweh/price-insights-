"""Limpeza dos dados: nulos, duplicatas, datas, moeda e nomes."""

import math
import re
from dataclasses import dataclass
from datetime import date, datetime
from numbers import Real

import pandas as pd

SEM_CATEGORIA = "Sem categoria"
TEXTOS_VAZIOS = {"", "-", "n/a", "nan", "null"}

# Em todos os formatos com barra ou traço o dia vem antes do mês (padrão do Brasil).
FORMATOS_DE_DATA = ["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"]

# 1.299,90 | 1.299 | 1299,90 | 1299
PRECO_BRASILEIRO = re.compile(r"\d{1,3}(\.\d{3})+(,\d+)?|\d+(,\d+)?")
# 1299.90
PRECO_COM_PONTO = re.compile(r"\d+\.\d+")


@dataclass
class Relatorio:
    """O que a limpeza fez, para mostrar ao usuário."""

    linhas_recebidas: int
    sem_produto: int
    data_invalida: int
    preco_invalido: int
    duplicadas: int
    categorias_preenchidas: int
    linhas_finais: int


def limpar_texto(valor):
    """Remove espaços sobrando; devolve None se não houver conteúdo."""
    if pd.isna(valor):
        return None
    texto = " ".join(str(valor).split())
    if texto.lower() in TEXTOS_VAZIOS:
        return None
    return texto


def converter_preco(valor):
    """Converte 'R$ 1.299,90' em 1299.9; devolve None se não for um preço válido."""
    if pd.isna(valor):
        return None

    if isinstance(valor, Real):
        numero = float(valor)
    else:
        texto = re.sub(r"R\$|\s", "", str(valor))
        if PRECO_BRASILEIRO.fullmatch(texto):
            numero = float(texto.replace(".", "").replace(",", "."))
        elif PRECO_COM_PONTO.fullmatch(texto):
            numero = float(texto)
        else:
            return None

    if not math.isfinite(numero):
        return None
    numero = round(numero, 2)
    return numero if numero > 0 else None


def converter_data(valor):
    """Converte uma data para o texto 'AAAA-MM-DD'; devolve None se for inválida."""
    if pd.isna(valor):
        return None
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%Y-%m-%d")

    partes = str(valor).split()
    if not partes:
        return None
    texto = partes[0]  # descarta um horário depois da data

    for formato in FORMATOS_DE_DATA:
        try:
            return datetime.strptime(texto, formato).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def chave(nome):
    """Forma usada para comparar nomes: 'NOTEBOOK' e 'Notebook' são iguais."""
    return nome.casefold()


def limpar(tabela):
    """Recebe a tabela lida do arquivo e devolve (tabela_limpa, relatorio)."""
    dados = pd.DataFrame(
        {
            "data": tabela["data"].map(converter_data),
            "produto": tabela["produto"].map(limpar_texto),
            "categoria": tabela["categoria"].map(limpar_texto),
            "preco": tabela["preco"].map(converter_preco),
        }
    )

    # Cada linha descartada é contada uma vez só, no primeiro motivo encontrado.
    sem_produto = dados["produto"].isna()
    data_invalida = ~sem_produto & dados["data"].isna()
    preco_invalido = ~sem_produto & ~data_invalida & dados["preco"].isna()
    dados = dados[~(sem_produto | data_invalida | preco_invalido)].copy()

    dados["produto_chave"] = dados["produto"].map(chave)
    dados["produto"] = _grafia_mais_comum(dados, "produto_chave", "produto")

    categorias_preenchidas = _definir_categorias(dados)

    # Mesmo produto na mesma data: fica a última linha do arquivo.
    antes = len(dados)
    dados = dados.drop_duplicates(subset=["produto_chave", "data"], keep="last")
    duplicadas = antes - len(dados)

    dados = dados[["data", "produto", "categoria", "preco"]]
    dados = dados.sort_values(["produto", "data"]).reset_index(drop=True)

    relatorio = Relatorio(
        linhas_recebidas=len(tabela),
        sem_produto=int(sem_produto.sum()),
        data_invalida=int(data_invalida.sum()),
        preco_invalido=int(preco_invalido.sum()),
        duplicadas=duplicadas,
        categorias_preenchidas=categorias_preenchidas,
        linhas_finais=len(dados),
    )
    return dados, relatorio


def _grafia_mais_comum(dados, coluna_chave, coluna_nome):
    """Para cada chave, escolhe a escrita que mais aparece no arquivo."""
    return dados.groupby(coluna_chave)[coluna_nome].transform(
        lambda nomes: nomes.mode().iloc[0]
    )


def _definir_categorias(dados):
    """Dá a cada produto uma única categoria e devolve quantos vazios foram preenchidos."""
    vazias = dados["categoria"].isna()

    conhecidas = dados[~vazias].copy()
    conhecidas["categoria_chave"] = conhecidas["categoria"].map(chave)
    conhecidas["categoria"] = _grafia_mais_comum(
        conhecidas, "categoria_chave", "categoria"
    )

    # Se o produto mudou de categoria no arquivo, vale a última informada.
    por_produto = conhecidas.groupby("produto_chave")["categoria"].last()
    dados["categoria"] = dados["produto_chave"].map(por_produto)

    preenchidas = int((vazias & dados["categoria"].notna()).sum())
    dados["categoria"] = dados["categoria"].fillna(SEM_CATEGORIA)
    return preenchidas
