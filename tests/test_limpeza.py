from datetime import date, datetime

import pandas as pd
import pytest

from monitor_precos.limpeza import (
    SEM_CATEGORIA,
    converter_data,
    converter_preco,
    limpar,
    limpar_texto,
)


def tabela(*linhas):
    return pd.DataFrame(linhas, columns=["data", "produto", "categoria", "preco"])


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("R$ 1.299,90", 1299.90),
        ("R$\xa01.299,90", 1299.90),
        ("1.299", 1299.0),
        ("1299,9", 1299.9),
        ("1299.90", 1299.9),
        (10, 10.0),
        ("consultar", None),
        ("1,299.90", None),
        ("-5", None),
        ("0", None),
        ("", None),
        (float("nan"), None),
        (None, None),
    ],
)
def test_converter_preco(entrada, esperado):
    assert converter_preco(entrada) == esperado


@pytest.mark.parametrize(
    "entrada",
    [
        "05/01/2025",
        "05-01-2025",
        "2025-01-05",
        "05/01/25",
        "2025-01-05 14:30:00",
        date(2025, 1, 5),
        datetime(2025, 1, 5, 14, 30),
    ],
)
def test_converter_data_em_varios_formatos(entrada):
    assert converter_data(entrada) == "2025-01-05"


@pytest.mark.parametrize("entrada", ["31/02/2025", "ontem", "", "  ", None, pd.NaT])
def test_converter_data_invalida(entrada):
    assert converter_data(entrada) is None


def test_limpar_texto():
    assert limpar_texto("  Café   Torrado ") == "Café Torrado"
    assert limpar_texto("N/A") is None


def test_descarta_linhas_invalidas_contando_cada_uma_uma_vez():
    limpo, relatorio = limpar(
        tabela(
            ["05/01/2025", None, "Casa", "x"],
            ["ontem", "Mesa", "Casa", "x"],
            ["05/01/2025", "Mesa", "Casa", "x"],
            ["06/01/2025", "Mesa", "Casa", "10"],
        )
    )
    assert len(limpo) == 1
    assert relatorio.sem_produto == 1
    assert relatorio.data_invalida == 1
    assert relatorio.preco_invalido == 1


def test_duplicata_fica_com_a_ultima_linha_e_unifica_o_nome():
    limpo, relatorio = limpar(
        tabela(
            ["05/01/2025", "Mesa", "Casa", "10"],
            ["06/01/2025", "Mesa", "Casa", "11"],
            ["2025-01-05", "  MESA ", "casa", "12"],
        )
    )
    assert relatorio.duplicadas == 1
    assert limpo["produto"].unique().tolist() == ["Mesa"]
    assert limpo["categoria"].unique().tolist() == ["Casa"]
    assert limpo["preco"].tolist() == [12.0, 11.0]


def test_categoria_vazia_herda_a_do_mesmo_produto():
    limpo, relatorio = limpar(
        tabela(
            ["05/01/2025", "Mesa", None, "10"],
            ["06/01/2025", "Mesa", "Casa", "11"],
            ["05/01/2025", "Copo", None, "2"],
        )
    )
    assert limpo.set_index("produto")["categoria"].to_dict() == {
        "Copo": SEM_CATEGORIA,
        "Mesa": "Casa",
    }
    assert relatorio.categorias_preenchidas == 1


def test_arquivo_sem_nenhuma_categoria():
    limpo, _ = limpar(tabela(["05/01/2025", "Mesa", None, "10"]))
    assert limpo["categoria"].tolist() == [SEM_CATEGORIA]


def test_arquivo_sem_nenhuma_linha_valida():
    limpo, relatorio = limpar(tabela([None, None, None, None]))
    assert limpo.empty
    assert relatorio.linhas_finais == 0
