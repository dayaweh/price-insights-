"""Consultas SQL que geram os indicadores.

Todas aceitam um período opcional (`inicio` e `fim` no formato 'AAAA-MM-DD')
e devolvem uma tabela do pandas. Os preços saem em reais.
"""

import pandas as pd

PRIMEIRA_DATA = "0000-01-01"
ULTIMA_DATA = "9999-12-31"


def media_por_categoria(conexao, inicio=None, fim=None):
    sql = """
        SELECT c.nome                                  AS categoria,
               COUNT(DISTINCT p.id)                    AS produtos,
               COUNT(*)                                AS registros,
               ROUND(AVG(pr.preco_centavos) / 100.0, 2) AS preco_medio
        FROM precos AS pr
        JOIN produtos AS p   ON p.id = pr.produto_id
        JOIN categorias AS c ON c.id = p.categoria_id
        WHERE pr.data BETWEEN ? AND ?
        GROUP BY c.id, c.nome
        ORDER BY preco_medio DESC
    """
    return _consultar(conexao, sql, _periodo(inicio, fim))


def maiores_altas(conexao, limite=5, inicio=None, fim=None):
    return _maiores_variacoes(conexao, 1, limite, inicio, fim)


def maiores_quedas(conexao, limite=5, inicio=None, fim=None):
    return _maiores_variacoes(conexao, -1, limite, inicio, fim)


def _maiores_variacoes(conexao, sentido, limite, inicio, fim):
    """Compara o primeiro e o último preço. `sentido`: 1 para altas, -1 para quedas."""
    sql = """
        WITH numerados AS (
            SELECT produto_id,
                   data,
                   preco_centavos,
                   ROW_NUMBER() OVER (PARTITION BY produto_id ORDER BY data)
                       AS do_inicio,
                   ROW_NUMBER() OVER (PARTITION BY produto_id ORDER BY data DESC)
                       AS do_fim
            FROM precos
            WHERE data BETWEEN ? AND ?
        ),
        extremos AS (
            SELECT produto_id,
                   MAX(CASE WHEN do_inicio = 1 THEN preco_centavos END) AS inicial,
                   MAX(CASE WHEN do_fim = 1 THEN preco_centavos END)    AS final
            FROM numerados
            GROUP BY produto_id
            HAVING COUNT(*) >= 2
        ),
        variacoes AS (
            SELECT produto_id,
                   inicial,
                   final,
                   (final - inicial) * 100.0 / inicial AS variacao
            FROM extremos
        )
        SELECT p.nome                 AS produto,
               c.nome                 AS categoria,
               v.inicial / 100.0      AS preco_inicial,
               v.final / 100.0        AS preco_final,
               ROUND(v.variacao, 1)   AS variacao_pct
        FROM variacoes AS v
        JOIN produtos AS p   ON p.id = v.produto_id
        JOIN categorias AS c ON c.id = p.categoria_id
        WHERE v.variacao * ? > 0
        ORDER BY v.variacao * ? DESC
        LIMIT ?
    """
    parametros = (*_periodo(inicio, fim), sentido, sentido, limite)
    return _consultar(conexao, sql, parametros)


def listar_produtos(conexao):
    linhas = conexao.execute("SELECT nome FROM produtos ORDER BY chave").fetchall()
    return [linha[0] for linha in linhas]


def periodo_disponivel(conexao):
    """Devolve (primeira_data, ultima_data), ou (None, None) com o banco vazio."""
    return conexao.execute("SELECT MIN(data), MAX(data) FROM precos").fetchone()


def evolucao_preco(conexao, produto, inicio=None, fim=None):
    sql = """
        SELECT pr.data,
               pr.preco_centavos / 100.0 AS preco,
               ROUND(
                   (pr.preco_centavos - LAG(pr.preco_centavos) OVER (ORDER BY pr.data))
                   * 100.0 / LAG(pr.preco_centavos) OVER (ORDER BY pr.data),
                   1
               ) AS variacao_pct
        FROM precos AS pr
        JOIN produtos AS p ON p.id = pr.produto_id
        WHERE p.nome = ? AND pr.data BETWEEN ? AND ?
        ORDER BY pr.data
    """
    return _consultar(conexao, sql, (produto, *_periodo(inicio, fim)))


def outliers(conexao, limite_pct=30, minimo_registros=4, inicio=None, fim=None):
    """Preços que se afastam mais de `limite_pct`% da mediana do próprio produto."""
    sql = """
        WITH periodo AS (
            SELECT produto_id, data, preco_centavos
            FROM precos
            WHERE data BETWEEN ? AND ?
        ),
        ordenados AS (
            SELECT produto_id,
                   preco_centavos,
                   ROW_NUMBER() OVER (PARTITION BY produto_id ORDER BY preco_centavos)
                       AS posicao,
                   COUNT(*) OVER (PARTITION BY produto_id) AS total
            FROM periodo
        ),
        medianas AS (
            -- Total ímpar: as duas contas dão a mesma posição do meio.
            -- Total par: dão as duas posições centrais, e tiramos a média.
            SELECT produto_id, AVG(preco_centavos) AS mediana
            FROM ordenados
            WHERE total >= ?
              AND posicao IN ((total + 1) / 2, (total + 2) / 2)
            GROUP BY produto_id
        )
        SELECT p.nome                    AS produto,
               pe.data,
               pe.preco_centavos / 100.0 AS preco,
               ROUND(m.mediana / 100.0, 2) AS preco_tipico,
               ROUND((pe.preco_centavos - m.mediana) * 100.0 / m.mediana, 1)
                   AS desvio_pct
        FROM periodo AS pe
        JOIN medianas AS m ON m.produto_id = pe.produto_id
        JOIN produtos AS p ON p.id = pe.produto_id
        WHERE ABS(pe.preco_centavos - m.mediana) * 100.0 / m.mediana > ?
        ORDER BY ABS(pe.preco_centavos - m.mediana) / m.mediana DESC
    """
    parametros = (*_periodo(inicio, fim), minimo_registros, limite_pct)
    return _consultar(conexao, sql, parametros)


def _periodo(inicio, fim):
    return (str(inicio or PRIMEIRA_DATA), str(fim or ULTIMA_DATA))


def _consultar(conexao, sql, parametros):
    return pd.read_sql_query(sql, conexao, params=parametros)
