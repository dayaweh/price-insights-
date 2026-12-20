import pytest

from monitor_precos import consultas


def test_media_por_categoria(com_dados):
    medias = consultas.media_por_categoria(com_dados).set_index("categoria")
    assert medias.loc["Casa", "preco_medio"] == 140.83
    assert medias.loc["Casa", "produtos"] == 2
    assert medias.loc["Alimentos", "registros"] == 1


def test_altas_e_quedas_ignoram_produto_com_um_registro(com_dados):
    altas = consultas.maiores_altas(com_dados)
    quedas = consultas.maiores_quedas(com_dados)
    assert altas[["produto", "variacao_pct"]].values.tolist() == [["Mesa", 20.0]]
    assert quedas[["produto", "variacao_pct"]].values.tolist() == [["Copo", -50.0]]


def test_variacao_respeita_o_periodo(com_dados):
    altas = consultas.maiores_altas(com_dados, inicio="2025-01-01", fim="2025-02-01")
    assert altas["variacao_pct"].tolist() == [10.0]


def test_evolucao_compara_com_o_registro_anterior(com_dados):
    evolucao = consultas.evolucao_preco(com_dados, "Mesa")
    assert evolucao["preco"].tolist() == [100.0, 110.0, 500.0, 120.0]
    assert evolucao["variacao_pct"].tolist()[1:] == [10.0, 354.5, -76.0]


def test_outlier_usa_a_mediana_do_produto(com_dados):
    fora = consultas.outliers(com_dados)
    assert fora[["produto", "preco", "preco_tipico"]].values.tolist() == [
        ["Mesa", 500.0, 115.0]
    ]


def test_outlier_exige_quatro_registros(com_dados):
    assert consultas.outliers(com_dados, fim="2025-03-01").empty


@pytest.mark.parametrize(
    "consulta",
    [
        consultas.media_por_categoria,
        consultas.maiores_altas,
        consultas.maiores_quedas,
        consultas.outliers,
    ],
)
def test_consultas_com_banco_vazio(conexao, consulta):
    assert consulta(conexao).empty


def test_periodo_e_lista_de_produtos(com_dados):
    assert consultas.periodo_disponivel(com_dados) == ("2025-01-01", "2025-04-01")
    assert consultas.listar_produtos(com_dados) == ["Café", "Copo", "Mesa"]
