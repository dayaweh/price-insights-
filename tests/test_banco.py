import sqlite3

import pytest
from conftest import PRECOS, montar_tabela

from monitor_precos import banco
from monitor_precos.limpeza import SEM_CATEGORIA


def categoria_de(conexao, produto):
    sql = """
        SELECT c.nome FROM produtos AS p
        JOIN categorias AS c ON c.id = p.categoria_id
        WHERE p.nome = ?
    """
    return conexao.execute(sql, (produto,)).fetchone()[0]


def test_gravar_duas_vezes_nao_duplica(conexao):
    primeiro = banco.gravar(conexao, montar_tabela(PRECOS))
    segundo = banco.gravar(conexao, montar_tabela(PRECOS))
    assert (primeiro.novos, primeiro.atualizados, primeiro.sem_mudanca) == (7, 0, 0)
    assert (segundo.novos, segundo.atualizados, segundo.sem_mudanca) == (0, 0, 7)


def test_mesmo_produto_e_data_atualiza_o_preco(com_dados):
    nova = montar_tabela([("2025-01-01", "MESA", "Casa", 99.99)])
    resultado = banco.gravar(com_dados, nova)
    assert resultado.atualizados == 1
    sql = "SELECT preco_centavos FROM precos ORDER BY id LIMIT 1"
    assert com_dados.execute(sql).fetchone()[0] == 9999


def test_sem_categoria_nao_apaga_a_conhecida(com_dados):
    banco.gravar(com_dados, montar_tabela([("2025-05-01", "Mesa", SEM_CATEGORIA, 1.0)]))
    assert categoria_de(com_dados, "Mesa") == "Casa"


def test_categoria_nova_substitui_a_antiga(com_dados):
    banco.gravar(com_dados, montar_tabela([("2025-05-01", "Mesa", "Móveis", 1.0)]))
    assert categoria_de(com_dados, "Mesa") == "Móveis"


def test_erro_no_meio_nao_grava_nada(conexao):
    linhas = [("2025-01-01", "Mesa", "Casa", 10.0), ("2025-01-02", "Mesa", "Casa", -1.0)]
    with pytest.raises(sqlite3.IntegrityError):
        banco.gravar(conexao, montar_tabela(linhas))
    assert conexao.execute("SELECT COUNT(*) FROM precos").fetchone()[0] == 0


def test_limpar_banco(com_dados):
    banco.limpar_banco(com_dados)
    for tabela in ["precos", "produtos", "categorias"]:
        assert com_dados.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0] == 0
