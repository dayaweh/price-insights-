import io

import pandas as pd
import pytest

from monitor_precos.ingestao import ErroDeArquivo, ler_arquivo


def enviado(conteudo, nome="precos.csv"):
    """Imita o arquivo que o Streamlit entrega no upload."""
    arquivo = io.BytesIO(conteudo)
    arquivo.name = nome
    return arquivo


@pytest.mark.parametrize("codificacao", ["utf-8", "utf-8-sig", "cp1252"])
def test_le_csv_com_ponto_e_virgula_em_varias_codificacoes(codificacao):
    texto = "Data;Produto;Categoria;Preço\n05/01/2025;Café;Alimentos;R$ 1.299,90\n"
    tabela = ler_arquivo(enviado(texto.encode(codificacao)))
    assert tabela.columns.tolist() == ["data", "produto", "categoria", "preco"]
    assert tabela.iloc[0].tolist() == ["05/01/2025", "Café", "Alimentos", "R$ 1.299,90"]


def test_le_csv_com_virgula_e_ignora_colunas_extras():
    texto = b'data,produto,categoria,preco,loja\n05/01/2025,Mesa,Casa,"1.299,90",A\n'
    tabela = ler_arquivo(enviado(texto))
    assert tabela["preco"].tolist() == ["1.299,90"]
    assert "loja" not in tabela.columns


def test_le_excel():
    memoria = io.BytesIO()
    pd.DataFrame(
        {"data": ["05/01/2025"], "produto": ["Mesa"], "categoria": ["Casa"], "preco": [10]}
    ).to_excel(memoria, index=False)
    tabela = ler_arquivo(enviado(memoria.getvalue(), "precos.xlsx"))
    assert tabela["preco"].tolist() == [10]


def test_separador_sobrando_no_fim_das_linhas_nao_desloca_as_colunas():
    texto = b"data;produto;categoria;preco\n05/01/2025;Mesa;Casa;10;\n"
    tabela = ler_arquivo(enviado(texto))
    assert tabela.iloc[0].tolist() == ["05/01/2025", "Mesa", "Casa", "10"]


@pytest.mark.parametrize(
    "conteudo, nome, mensagem",
    [
        (b"", "vazio.csv", "vazio"),
        (b"a;b\n1;2\n", "outro.csv", "Colunas ausentes"),
        (b"x", "precos.pdf", "Formato"),
        (b"isto nao e um excel", "precos.xlsx", "Excel"),
        # Vírgula decimal sem aspas em um CSV separado por vírgulas.
        (b"data,produto,categoria,preco\n05/01/2025,Mesa,Casa,10,90\n", "a.csv", "mais campos"),
    ],
)
def test_arquivo_com_problema(conteudo, nome, mensagem):
    with pytest.raises(ErroDeArquivo, match=mensagem):
        ler_arquivo(enviado(conteudo, nome))
