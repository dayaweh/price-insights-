"""Peças reaproveitadas pelos testes."""

import pandas as pd
import pytest

from monitor_precos import banco

PRECOS = [
    ("2025-01-01", "Mesa", "Casa", 100.0),
    ("2025-02-01", "Mesa", "Casa", 110.0),
    ("2025-03-01", "Mesa", "Casa", 500.0),
    ("2025-04-01", "Mesa", "Casa", 120.0),
    ("2025-01-01", "Copo", "Casa", 10.0),
    ("2025-04-01", "Copo", "Casa", 5.0),
    ("2025-01-01", "Café", "Alimentos", 20.0),
]


def montar_tabela(linhas):
    return pd.DataFrame(linhas, columns=["data", "produto", "categoria", "preco"])


@pytest.fixture
def conexao():
    """Um banco novo na memória para cada teste."""
    with banco.conectar(":memory:") as conexao:
        yield conexao


@pytest.fixture
def com_dados(conexao):
    banco.gravar(conexao, montar_tabela(PRECOS))
    return conexao
