"""Criação das tabelas e gravação dos dados no SQLite."""

import os
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from monitor_precos.limpeza import SEM_CATEGORIA, chave

# A variável de ambiente permite usar outro banco em testes e nos prints.
CAMINHO_PADRAO = Path(
    os.environ.get("MONITOR_PRECOS_DB")
    or Path(__file__).resolve().parent.parent / "data" / "precos.db"
)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS categorias (
    id    INTEGER PRIMARY KEY,
    nome  TEXT NOT NULL,
    chave TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS produtos (
    id           INTEGER PRIMARY KEY,
    nome         TEXT NOT NULL,
    chave        TEXT NOT NULL UNIQUE,
    categoria_id INTEGER NOT NULL REFERENCES categorias (id)
);

CREATE TABLE IF NOT EXISTS precos (
    id             INTEGER PRIMARY KEY,
    produto_id     INTEGER NOT NULL REFERENCES produtos (id),
    data           TEXT    NOT NULL,
    preco_centavos INTEGER NOT NULL CHECK (preco_centavos > 0),
    UNIQUE (produto_id, data)
);
"""


@dataclass
class ResultadoGravacao:
    novos: int
    atualizados: int
    sem_mudanca: int


@contextmanager
def conectar(caminho=CAMINHO_PADRAO):
    """Abre o banco (criando o que faltar) e garante que ele será fechado."""
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    try:
        # O SQLite só confere as chaves estrangeiras se isto for ligado.
        conexao.execute("PRAGMA foreign_keys = ON")
        conexao.executescript(ESQUEMA)
        yield conexao
    finally:
        conexao.close()


def gravar(conexao, dados):
    """Grava a tabela já limpa, somando ao histórico existente."""
    total_antes = _contar_precos(conexao)
    alterados = 0

    # "with conexao" é uma transação: ou grava tudo, ou não grava nada.
    with conexao:
        for linha in dados.itertuples(index=False):
            produto_id = _obter_produto(conexao, linha.produto, linha.categoria)
            cursor = conexao.execute(
                """
                INSERT INTO precos (produto_id, data, preco_centavos)
                VALUES (?, ?, ?)
                ON CONFLICT (produto_id, data) DO UPDATE
                    SET preco_centavos = excluded.preco_centavos
                    WHERE preco_centavos <> excluded.preco_centavos
                """,
                (produto_id, linha.data, int(round(linha.preco * 100))),
            )
            alterados += cursor.rowcount

    novos = _contar_precos(conexao) - total_antes
    return ResultadoGravacao(
        novos=novos,
        atualizados=alterados - novos,
        sem_mudanca=len(dados) - alterados,
    )


def limpar_banco(conexao):
    """Apaga todos os dados, mantendo as tabelas."""
    with conexao:
        # A ordem importa: primeiro quem aponta, depois quem é apontado.
        conexao.execute("DELETE FROM precos")
        conexao.execute("DELETE FROM produtos")
        conexao.execute("DELETE FROM categorias")


def _contar_precos(conexao):
    return conexao.execute("SELECT COUNT(*) FROM precos").fetchone()[0]


def _obter_categoria(conexao, nome):
    conexao.execute(
        "INSERT INTO categorias (nome, chave) VALUES (?, ?) "
        "ON CONFLICT (chave) DO NOTHING",
        (nome, chave(nome)),
    )
    return conexao.execute(
        "SELECT id FROM categorias WHERE chave = ?", (chave(nome),)
    ).fetchone()[0]


def _obter_produto(conexao, nome, categoria):
    """Devolve o id do produto, criando-o ou atualizando a categoria."""
    existente = conexao.execute(
        "SELECT id FROM produtos WHERE chave = ?", (chave(nome),)
    ).fetchone()

    if existente is None:
        cursor = conexao.execute(
            "INSERT INTO produtos (nome, chave, categoria_id) VALUES (?, ?, ?)",
            (nome, chave(nome), _obter_categoria(conexao, categoria)),
        )
        return cursor.lastrowid

    # Um arquivo sem categoria não apaga a que já era conhecida.
    if categoria != SEM_CATEGORIA:
        conexao.execute(
            "UPDATE produtos SET categoria_id = ? WHERE id = ?",
            (_obter_categoria(conexao, categoria), existente[0]),
        )
    return existente[0]
