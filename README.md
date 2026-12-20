# Monitor de Preços

Aplicação web que recebe uma planilha de preços, limpa os dados, grava em um banco SQL e mostra indicadores e gráficos automaticamente.

![Preço médio por categoria](docs/img/categorias.png)

## O problema

Quem acompanha preços de produtos costuma ter planilhas com datas em vários formatos, valores escritos como texto (`R$ 1.299,90`), linhas repetidas e campos vazios. Antes de responder perguntas simples, como "o que mais subiu?", é preciso arrumar tudo à mão. O Monitor de Preços faz essa limpeza e responde em poucos cliques.

## Funcionalidades

- Upload de arquivos CSV ou Excel (`.xlsx`)
- Limpeza automática, com relatório do que foi descartado e por quê
- Histórico acumulado: reenviar um arquivo não duplica dados
- Preço médio por categoria
- Maiores altas e maiores quedas no período
- Evolução do preço de cada produto
- Detecção de preços fora da curva, com limite ajustável
- Filtro por período

## Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.11+ | Linguagem |
| pandas | Leitura e limpeza dos dados |
| SQLite (`sqlite3`) | Banco de dados, com `JOIN`, `GROUP BY` e funções de janela |
| Streamlit | Interface web |
| pytest | Testes automatizados |

## Como instalar e rodar

Você precisa ter o [Python](https://www.python.org/downloads/) 3.11 ou mais novo e o [Git](https://git-scm.com/).

**1. Baixe o projeto**

```bash
git clone https://github.com/dayaweh/price-insights-.git
cd price-insights-
```

**2. Crie o ambiente virtual e instale as bibliotecas**

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Linux ou macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

**3. Rode o app**

```powershell
.venv\Scripts\python -m streamlit run app.py
```

No Linux ou macOS, use `.venv/bin/python` no lugar de `.venv\Scripts\python`. O navegador abre em `http://localhost:8501`.

**4. Rode os testes**

```powershell
.venv\Scripts\python -m pytest
```

## Formato do arquivo

O arquivo precisa das colunas `data`, `produto`, `categoria` e `preco`. Colunas extras são ignoradas.

```csv
data;produto;categoria;preco
05/01/2025;Café Torrado 500g;Alimentos;R$ 18,90
2025-02-05;Café Torrado 500g;;19,50
```

| Situação | O que acontece |
|---|---|
| Datas `05/01/2025`, `05-01-2025`, `05/01/25`, `2025-01-05` | Aceitas, sempre com o dia antes do mês |
| Preços `R$ 1.299,90`, `1299,90`, `1299.90` | Aceitos. `1.299` é lido como mil duzentos e noventa e nove |
| Sem produto, data ou preço válido | Linha descartada e contada no relatório |
| Sem categoria | Usa a do mesmo produto, ou "Sem categoria" |
| Mesmo produto e data | Vale o registro mais recente |

## Exemplos de uso

Envie `data/exemplo_precos.csv` (dados fictícios, com sujeira proposital) e clique em **Importar arquivo**. Das 303 linhas, 275 são aproveitadas.

**Maiores altas e quedas**

![Maiores altas e quedas](docs/img/altas-e-quedas.png)

**Evolução do preço de um produto**

![Evolução de preço](docs/img/evolucao.png)

**Preços fora da curva**

![Preços fora da curva](docs/img/fora-da-curva.png)

Os módulos também funcionam sem a interface:

```python
from monitor_precos import banco, consultas
from monitor_precos.ingestao import ler_arquivo
from monitor_precos.limpeza import limpar

dados, relatorio = limpar(ler_arquivo("data/exemplo_precos.csv"))
with banco.conectar() as conexao:
    banco.gravar(conexao, dados)
    print(consultas.maiores_altas(conexao))
```

## Estrutura de pastas

```
├── app.py               # interface Streamlit
├── monitor_precos/
│   ├── ingestao.py      # leitura de CSV e Excel
│   ├── limpeza.py       # nulos, duplicatas, datas e moeda
│   ├── banco.py         # tabelas e gravação
│   └── consultas.py     # SQL dos indicadores
├── tests/               # testes com pytest
├── data/                # arquivo de exemplo (o banco é criado aqui)
├── scripts/             # gerar o exemplo e os prints
└── docs/                # explicação do código e imagens
```

O código está explicado passo a passo em [docs/EXPLICACAO.md](docs/EXPLICACAO.md).

## Próximos passos

- Registrar a loja de cada preço e comparar lojas
- Mostrar a evolução do preço médio por categoria
- Exportar os resultados para CSV
- Comparar vários produtos no mesmo gráfico
- Avisar quando um produto passar de um preço definido
- Rodar os testes automaticamente com GitHub Actions
- Publicar no Streamlit Community Cloud
