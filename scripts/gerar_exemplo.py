"""Gera data/exemplo_precos.csv com preços fictícios e sujeira proposital.

Uso: python scripts/gerar_exemplo.py
"""

import csv
import random
from pathlib import Path

DESTINO = Path(__file__).resolve().parent.parent / "data" / "exemplo_precos.csv"
ANO = 2025

# categoria: [(produto, preço inicial, variação total no ano)]
CATALOGO = {
    "Informática": [
        ("Notebook 15 8GB", 3299.90, -0.12),
        ("Monitor 24 Full HD", 899.00, 0.04),
        ("Teclado Mecânico", 249.90, 0.10),
        ("Mouse sem Fio", 89.90, 0.02),
        ("SSD 1TB", 429.00, -0.22),
    ],
    "Celulares": [
        ("Smartphone 128GB", 1599.00, -0.15),
        ("Fone Bluetooth", 199.90, -0.08),
        ("Carregador Turbo", 79.90, 0.05),
        ("Smartwatch", 549.00, -0.10),
    ],
    "Eletrodomésticos": [
        ("Geladeira Frost Free", 2899.00, 0.09),
        ("Micro-ondas 30L", 649.00, 0.07),
        ("Fritadeira Elétrica", 379.90, -0.05),
        ("Liquidificador", 159.90, 0.06),
        ("Máquina de Lavar 11kg", 2199.00, 0.11),
    ],
    "Alimentos": [
        ("Café Torrado 500g", 18.90, 0.45),
        ("Arroz 5kg", 29.90, -0.18),
        ("Feijão 1kg", 8.49, 0.12),
        ("Azeite 500ml", 44.90, -0.30),
        ("Leite 1L", 5.29, 0.08),
    ],
    "Casa": [
        ("Jogo de Panelas", 329.90, 0.03),
        ("Aspirador Vertical", 289.00, -0.04),
        ("Cadeira de Escritório", 699.00, 0.13),
        ("Luminária de Mesa", 119.90, 0.01),
        ("Ventilador 40cm", 189.90, 0.20),
    ],
}

# (produto, mês, multiplicador): preços fora da curva colocados de propósito
FORA_DA_CURVA = [
    ("Monitor 24 Full HD", 7, 10.0),  # erro de digitação
    ("Smartphone 128GB", 11, 0.55),  # promoção agressiva
    ("Leite 1L", 5, 2.4),
]


def formatar_reais(valor):
    texto = f"{valor:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_preco(valor, sorteio):
    estilos = [
        f"R$ {formatar_reais(valor)}",
        formatar_reais(valor),
        f"{valor:.2f}",
    ]
    return sorteio.choices(estilos, weights=[7, 2, 1])[0]


def formatar_data(mes, dia, sorteio):
    estilos = [
        f"{dia:02d}/{mes:02d}/{ANO}",
        f"{ANO}-{mes:02d}-{dia:02d}",
        f"{dia:02d}-{mes:02d}-{ANO}",
        f"{dia:02d}/{mes:02d}/{ANO % 100}",
    ]
    return sorteio.choices(estilos, weights=[6, 2, 1, 1])[0]


def gerar_linhas(sorteio):
    linhas = []
    for categoria, produtos in CATALOGO.items():
        for produto, inicial, variacao in produtos:
            for mes in range(1, 13):
                tendencia = 1 + variacao * (mes - 1) / 11
                ruido = 1 + sorteio.uniform(-0.03, 0.03)
                preco = inicial * tendencia * ruido
                for nome, mes_estranho, fator in FORA_DA_CURVA:
                    if (nome, mes_estranho) == (produto, mes):
                        preco *= fator
                linhas.append(
                    {
                        "data": formatar_data(mes, sorteio.randint(1, 28), sorteio),
                        "produto": produto,
                        "categoria": categoria,
                        "preco": formatar_preco(preco, sorteio),
                    }
                )
    return linhas


def sujar(linhas, sorteio):
    # Cada linha sorteada recebe um único defeito.
    escolhidas = sorteio.sample(range(len(linhas)), 40)
    for i in escolhidas[:6]:
        linhas[i]["preco"] = ""
    for i in escolhidas[6:14]:
        linhas[i]["categoria"] = ""
    for i in escolhidas[14:17]:
        linhas[i]["data"] = ""
    for i in escolhidas[17:19]:
        linhas[i]["produto"] = ""
    for i in escolhidas[19:21]:
        linhas[i]["preco"] = "consultar"
    for i in escolhidas[21:31]:
        linhas[i]["produto"] = f"  {linhas[i]['produto'].upper()} "
    for i in escolhidas[31:40]:
        linhas[i]["categoria"] = linhas[i]["categoria"].lower()

    duplicadas = [dict(linha) for linha in sorteio.sample(linhas, 15)]
    linhas += duplicadas
    sorteio.shuffle(linhas)
    return linhas


def main():
    sorteio = random.Random(42)  # semente fixa: o arquivo sai sempre igual
    linhas = sujar(gerar_linhas(sorteio), sorteio)

    DESTINO.parent.mkdir(exist_ok=True)
    with DESTINO.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(
            arquivo, fieldnames=["data", "produto", "categoria", "preco"], delimiter=";"
        )
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"{len(linhas)} linhas gravadas em {DESTINO}")


if __name__ == "__main__":
    main()
