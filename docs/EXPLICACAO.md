# Explicação do projeto

## Etapa 1: ingestão e limpeza

**Ideia geral.** `ingestao.py` abre o arquivo e entrega uma tabela. `limpeza.py` transforma essa tabela bagunçada em dados confiáveis. Separar os dois permite testar a limpeza sem precisar de arquivo nenhum.

**pandas em duas frases.** Um `DataFrame` é uma tabela (como uma planilha) e uma `Series` é uma coluna. `coluna.map(funcao)` aplica a função em cada célula.

### requirements.txt
Lista as bibliotecas do projeto. `>=2.2,<3` aceita atualizações, mas não a próxima versão grande, que pode quebrar o código. Alternativa: travar versões exatas (`==`), mais previsível e mais trabalhoso de atualizar. O ambiente virtual `.venv` guarda essas bibliotecas separadas das do resto do computador.

### ingestao.py

**`ErroDeArquivo`**: um tipo de erro próprio. A interface captura só ele e mostra a mensagem ao usuário; outros erros continuam aparecendo como falha, porque são bugs. Alternativa: usar `ValueError`, que se mistura com erros internos.

**`ler_arquivo`**: aceita um caminho (útil em testes) ou o objeto de upload do Streamlit. Lê os bytes, olha a extensão e escolhe o leitor. Alternativa: passar o arquivo direto ao pandas; ler os bytes antes permite tratar a codificação.

**`_ler_csv`**: CSV é texto, e texto precisa de uma codificação para os acentos. Tenta UTF-8 e, se falhar, `cp1252` (Excel em português). Descobre o separador contando `;` e `,` na primeira linha. `dtype=str` impede o pandas de adivinhar tipos: `"1.299"` viraria o número 1,299. Alternativa: `sep=None`, que adivinha o separador, mas erra mais.

**`_ler_excel`**: o `read_excel` usa a biblioteca `openpyxl`. Aqui o `except Exception` é amplo de propósito, porque um arquivo corrompido gera erros de vários tipos.

**`_normalizar_nome_coluna`**: tira acentos, espaços e maiúsculas, então `" Preço "` é reconhecido como `preco`.

**`_padronizar_colunas`**: confere se existem `data, produto, categoria, preco`, sem repetição, e descarta as colunas extras. Falhar cedo, com mensagem clara, é melhor que quebrar lá na frente.

O `_` no começo do nome significa "função de uso interno deste arquivo".

### limpeza.py

**Constantes e expressões regulares.** Uma expressão regular é um molde de texto. `\d` é um dígito, `+` é "um ou mais", `{3}` é "exatamente três". `PRECO_BRASILEIRO` aceita `1.299,90` e `1299,90`; `PRECO_COM_PONTO` aceita `1299.90`.

**`Relatorio`**: um `dataclass` é uma classe feita para guardar dados. Alternativa: um dicionário, em que um nome digitado errado passa despercebido.

**`limpar_texto`**: junta espaços repetidos (`split` seguido de `join`) e trata `""`, `"-"`, `"n/a"` como vazio. `None` é o "sem valor" do Python.

**`converter_preco`**: aceita número (vindo do Excel) ou texto. Remove `R$` e espaços e compara com os moldes. A ordem importa: `1.299` é testado primeiro como milhar brasileiro. Recusa zero, negativo e o que não reconhece. Alternativa: apenas trocar `,` por `.`, que aceitaria lixo ou leria valores errados em silêncio.

**`converter_data`**: tenta cada formato da lista até um funcionar. O resultado é sempre `AAAA-MM-DD`, porque nesse formato a ordem alfabética é a ordem cronológica e o SQLite o entende. Datas impossíveis, como 31/02, são recusadas. Alternativa: `pd.to_datetime` adivinhando o formato, que pode trocar dia por mês.

**`chave`**: `casefold` é um "minúsculas" que funciona bem com acentos.

**`limpar`**: a função principal.
1. Converte as quatro colunas.
2. Marca as linhas inválidas. Esses vetores de verdadeiro/falso se chamam máscaras; `~` é "não" e `&` é "e". Cada linha conta em um motivo só, então a soma do relatório fecha.
3. Unifica a escrita dos nomes.
4. Define as categorias.
5. Remove duplicatas de produto + data, ficando a última.
6. Ordena e monta o relatório.

Alternativa: preencher preços vazios com a média. Seria inventar dado, e distorceria os gráficos.

**`_grafia_mais_comum`**: `groupby` separa as linhas por produto; `mode` pega a escrita mais frequente. Alternativa: `.title()`, que estragaria nomes como "SSD 1TB".

**`_definir_categorias`**: cada produto fica com uma categoria só, a última informada. Linhas sem categoria herdam a do produto; se nenhuma linha tiver, vira "Sem categoria".

### scripts/gerar_exemplo.py
Cria o CSV fictício: 24 produtos em 12 meses, mais sujeira (vazios, duplicatas, nomes em maiúsculas, formatos variados) e três preços fora da curva. `random.Random(42)` usa uma semente fixa, então o arquivo sai sempre igual. Alternativa: digitar o CSV à mão, difícil de ajustar.

### Resultado com o arquivo de exemplo
303 linhas recebidas, 275 aproveitadas: 2 sem produto, 3 com data inválida, 9 com preço inválido e 14 duplicadas. 9 categorias foram preenchidas.
