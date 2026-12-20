"""Interface do Monitor de Preços.

Uso: streamlit run app.py
"""

from datetime import date

import pandas as pd
import streamlit as st

from monitor_precos import banco, consultas
from monitor_precos.ingestao import ErroDeArquivo, ler_arquivo
from monitor_precos.limpeza import limpar


def formatar_reais(valor):
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def formatar_percentual(valor):
    if pd.isna(valor):
        return "-"
    return f"{valor:+.1f}%".replace(".", ",")


def formatar_data(texto_iso):
    return date.fromisoformat(texto_iso).strftime("%d/%m/%Y")


def mostrar_tabela(tabela):
    """Formata preços, datas e percentuais e dá nomes legíveis às colunas."""
    colunas = {
        "categoria": ("Categoria", None),
        "produto": ("Produto", None),
        "produtos": ("Produtos", None),
        "registros": ("Registros", None),
        "data": ("Data", formatar_data),
        "preco": ("Preço", formatar_reais),
        "preco_medio": ("Preço médio", formatar_reais),
        "preco_inicial": ("Preço inicial", formatar_reais),
        "preco_final": ("Preço final", formatar_reais),
        "preco_tipico": ("Preço típico", formatar_reais),
        "variacao_pct": ("Variação", formatar_percentual),
        "desvio_pct": ("Diferença do típico", formatar_percentual),
    }
    exibicao = tabela.copy()
    for coluna in exibicao.columns:
        formatar = colunas[coluna][1]
        if formatar:
            exibicao[coluna] = exibicao[coluna].map(formatar)
    exibicao = exibicao.rename(columns={c: titulo for c, (titulo, _) in colunas.items()})
    st.dataframe(exibicao, hide_index=True)


def importar(arquivo):
    """Lê, limpa e grava o arquivo; devolve os relatórios para exibir."""
    dados, relatorio = limpar(ler_arquivo(arquivo))
    with banco.conectar() as conexao:
        resultado = banco.gravar(conexao, dados)
    return relatorio, resultado


def mostrar_relatorio(relatorio, resultado):
    st.success(
        f"Arquivo importado. Preços novos: {resultado.novos} · "
        f"atualizados: {resultado.atualizados} · "
        f"já estavam no banco: {resultado.sem_mudanca}"
    )
    with st.expander("O que a limpeza fez"):
        st.markdown(
            f"""
- Linhas no arquivo: **{relatorio.linhas_recebidas}**
- Descartadas sem produto: **{relatorio.sem_produto}**
- Descartadas com data vazia ou inválida: **{relatorio.data_invalida}**
- Descartadas com preço vazio ou inválido: **{relatorio.preco_invalido}**
- Duplicadas (mesmo produto e data): **{relatorio.duplicadas}**
- Categorias preenchidas: **{relatorio.categorias_preenchidas}**
- Linhas aproveitadas: **{relatorio.linhas_finais}**
"""
        )


def barra_lateral():
    with st.sidebar:
        st.header("Dados")
        arquivo = st.file_uploader("Arquivo CSV ou Excel", type=["csv", "xlsx"])
        st.caption("Colunas esperadas: data, produto, categoria, preco.")

        if st.button("Importar arquivo", type="primary", disabled=arquivo is None):
            try:
                st.session_state["relatorios"] = importar(arquivo)
            except ErroDeArquivo as erro:
                st.session_state.pop("relatorios", None)
                st.error(str(erro))

        st.divider()
        confirmado = st.checkbox("Quero apagar todos os dados")
        if st.button("Limpar banco", disabled=not confirmado):
            with banco.conectar() as conexao:
                banco.limpar_banco(conexao)
            st.session_state.pop("relatorios", None)


def escolher_periodo(primeira, ultima):
    primeira, ultima = date.fromisoformat(primeira), date.fromisoformat(ultima)
    esquerda, direita = st.columns(2)
    inicio = esquerda.date_input(
        "De", primeira, min_value=primeira, max_value=ultima, format="DD/MM/YYYY"
    )
    fim = direita.date_input(
        "Até", ultima, min_value=primeira, max_value=ultima, format="DD/MM/YYYY"
    )
    if inicio > fim:
        st.error("A data inicial precisa ser anterior à data final.")
        st.stop()
    return inicio, fim


def aba_categorias(conexao, inicio, fim):
    medias = consultas.media_por_categoria(conexao, inicio, fim)
    if medias.empty:
        st.info("Não há preços neste período.")
        return
    st.bar_chart(
        medias,
        x="categoria",
        y="preco_medio",
        x_label="Preço médio (R$)",
        y_label="",
        horizontal=True,
    )
    mostrar_tabela(medias)


def aba_variacoes(conexao, inicio, fim):
    st.caption("Compara o primeiro e o último preço de cada produto no período.")
    quantidade = st.slider("Quantos produtos mostrar", 3, 15, 5)
    secoes = [
        ("Maiores altas", consultas.maiores_altas, "Nenhum produto subiu no período."),
        ("Maiores quedas", consultas.maiores_quedas, "Nenhum produto caiu no período."),
    ]
    for titulo, consulta, vazio in secoes:
        st.subheader(titulo)
        tabela = consulta(conexao, quantidade, inicio, fim)
        if tabela.empty:
            st.info(vazio)
        else:
            mostrar_tabela(tabela)


def aba_evolucao(conexao, inicio, fim):
    produto = st.selectbox("Produto", consultas.listar_produtos(conexao))
    evolucao = consultas.evolucao_preco(conexao, produto, inicio, fim)
    if evolucao.empty:
        st.info("Não há preços deste produto no período.")
        return
    grafico = evolucao.assign(data=pd.to_datetime(evolucao["data"]))
    st.line_chart(grafico, x="data", y="preco", x_label="Data", y_label="Preço (R$)")
    mostrar_tabela(evolucao)


def aba_outliers(conexao, inicio, fim):
    st.caption(
        "Preços distantes do valor típico (mediana) do próprio produto. "
        "São considerados produtos com pelo menos 4 registros no período."
    )
    limite = st.slider("Diferença mínima (%)", 10, 100, 30, step=5)
    tabela = consultas.outliers(conexao, limite, inicio=inicio, fim=fim)
    if tabela.empty:
        st.info("Nenhum preço fora da curva com este limite.")
    else:
        mostrar_tabela(tabela)


def main():
    st.set_page_config(page_title="Monitor de Preços", layout="wide")
    st.title("Monitor de Preços")

    barra_lateral()
    if "relatorios" in st.session_state:
        mostrar_relatorio(*st.session_state["relatorios"])

    with banco.conectar() as conexao:
        primeira, ultima = consultas.periodo_disponivel(conexao)
        if primeira is None:
            st.info(
                "O banco está vazio. Envie um arquivo na barra lateral. "
                "Há um exemplo em data/exemplo_precos.csv."
            )
            return

        inicio, fim = escolher_periodo(primeira, ultima)
        nomes = ["Categorias", "Altas e quedas", "Evolução", "Fora da curva"]
        categorias, variacoes, evolucao, fora = st.tabs(nomes)
        with categorias:
            aba_categorias(conexao, inicio, fim)
        with variacoes:
            aba_variacoes(conexao, inicio, fim)
        with evolucao:
            aba_evolucao(conexao, inicio, fim)
        with fora:
            aba_outliers(conexao, inicio, fim)


main()
