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

## Etapa 2: banco de dados

**SQL em poucas linhas.** Um banco relacional guarda dados em tabelas. `INSERT` adiciona, `SELECT` consulta, `UPDATE` altera e `DELETE` apaga. O SQLite é um banco que cabe em um único arquivo e já vem com o Python.

**Por que `sqlite3` e não SQLAlchemy.** Com `sqlite3` o SQL aparece escrito no código, que é o que se quer aprender. SQLAlchemy ajuda em projetos maiores ou que trocam de banco, mas esconde parte do SQL.

### O desenho das tabelas
`categorias` ← `produtos` ← `precos`. Cada produto aponta para uma categoria, e cada preço aponta para um produto (chave estrangeira, `REFERENCES`). Assim o nome "Informática" é escrito uma vez só, e não em cada linha de preço. Isso se chama normalização. Alternativa: uma tabela só, mais simples, com texto repetido e sem o que juntar com `JOIN`.

- `PRIMARY KEY`: o número que identifica cada linha.
- `UNIQUE (produto_id, data)`: o próprio banco impede dois preços do mesmo produto no mesmo dia.
- `CHECK (preco_centavos > 0)`: segunda barreira contra preço inválido.
- `preco_centavos` inteiro: computadores guardam decimais com pequenos erros (`0.1 + 0.2` dá `0.30000000000000004`). Em centavos a conta é exata. Alternativa: `REAL`.
- `data` como texto `AAAA-MM-DD`: o SQLite não tem um tipo de data próprio, e esse formato ordena corretamente.
- `IF NOT EXISTS`: pode rodar toda vez sem apagar nada.

### Funções de banco.py

**`ResultadoGravacao`**: quantos preços são novos, atualizados ou já existiam iguais.

**`conectar`**: usada com `with conectar() as conexao:`. O `@contextmanager` faz o que vem antes do `yield` rodar na entrada e o `finally` rodar na saída, mesmo com erro. Atenção: o `with` de uma conexão do `sqlite3` não a fecha, por isso criamos a nossa função. Alternativa: chamar `close()` à mão e esquecer um dia.

**`gravar`**: percorre as linhas e insere cada preço. `ON CONFLICT ... DO UPDATE` (chamado *upsert*) atualiza o preço quando produto e data já existem, e o `WHERE` evita "atualizar" para o mesmo valor. `with conexao` é uma transação: se uma linha falhar, nenhuma é gravada. Os `?` são parâmetros: o valor vai separado do comando, o que impede injeção de SQL. Nunca monte SQL juntando textos. Alternativa: `dados.to_sql()` do pandas, mais curto, sem controle sobre repetidos.

**`limpar_banco`**: apaga na ordem preços, produtos e categorias, para nenhuma linha ficar apontando para algo apagado.

**`_contar_precos`**: `COUNT(*)` antes e depois mostra quantas linhas são novas.

**`_obter_categoria`**: insere se não existir e devolve o `id`.

**`_obter_produto`**: cria o produto ou, se já existe, atualiza a categoria. "Sem categoria" nunca substitui uma categoria conhecida. O nome mantém a primeira grafia gravada.

## Etapa 3: consultas SQL

Os cálculos são feitos pelo banco, e o pandas só recebe o resultado.

### Vocabulário
- `SELECT ... FROM`: quais colunas, de qual tabela. `AS` dá um apelido.
- `WHERE`: filtra linhas. `ORDER BY`: ordena. `LIMIT`: corta a lista.
- `JOIN ... ON`: junta tabelas pela ligação entre elas.
- `GROUP BY`: resume várias linhas em uma por grupo, com `COUNT`, `AVG`, `MIN`, `MAX`.
- `HAVING`: o `WHERE` que filtra os grupos, depois do `GROUP BY`.
- `WITH nome AS (...)`: cria um resultado intermediário com nome (CTE), para montar a conta em passos.
- **Função de janela** (`... OVER (...)`): calcula olhando várias linhas, **sem** juntá-las. `PARTITION BY` separa por grupo e `ORDER BY` define a ordem dentro dele.

### Funções

**`media_por_categoria`**: junta preços, produtos e categorias e agrupa por categoria. É a média de todos os registros do período. Alternativa: tirar a média de cada produto e depois a média das médias, que dá o mesmo peso a produtos com poucos registros.

**`maiores_altas` e `maiores_quedas`**: chamam a mesma função com sentido `1` ou `-1`, evitando duas consultas quase iguais.

**`_maiores_variacoes`**, em três passos:
1. `numerados`: `ROW_NUMBER` numera os preços de cada produto do mais antigo ao mais novo (`do_inicio`) e ao contrário (`do_fim`).
2. `extremos`: `MAX(CASE WHEN ...)` pega o preço da linha número 1 de cada ordem. `HAVING COUNT(*) >= 2` exclui quem tem um registro só.
3. `variacoes`: `(final - inicial) * 100.0 / inicial`. O `100.0` evita divisão inteira, que cortaria os decimais.

Alternativa: `FIRST_VALUE` e `LAST_VALUE`; o `LAST_VALUE` tem uma pegadinha com o tamanho da janela.

**`listar_produtos`**: nomes para a caixa de seleção.

**`periodo_disponivel`**: primeira e última data gravadas, para o filtro da tela.

**`evolucao_preco`**: `LAG` busca o valor da linha anterior, o que dá a variação entre um registro e o seguinte. A primeira linha não tem anterior, então fica vazia. Alternativa: juntar a tabela com ela mesma, bem mais confuso.

**`outliers`**: o SQLite não tem função de mediana, então ela é montada: numera os preços de cada produto do menor ao maior, conta quantos são (`COUNT(*) OVER`) e tira a média das posições do meio. Depois mostra os preços que se afastam mais que o limite. Mediana em vez de média: um erro de digitação dez vezes maior puxa a média para cima, mas quase não mexe na mediana. Alternativa: desvio padrão (z-score), também distorcido pelo próprio erro. Limitação: uma alta real muito grande ao longo do tempo também aparece.

**`_periodo`** troca datas não informadas por limites bem amplos, então a consulta é sempre a mesma. **`_consultar`** executa o SQL com parâmetros e devolve um `DataFrame`.

### Resultado com o arquivo de exemplo
Os três preços fora da curva plantados (monitor, leite e smartphone) são exatamente os três encontrados. Médias, altas, quedas e quantidade de outliers foram conferidas com um cálculo separado em pandas.

## Etapa 4: interface com Streamlit

**Como o Streamlit funciona.** O `app.py` inteiro roda de novo, de cima para baixo, a cada clique. Cada comando `st.` desenha um elemento na página. Para lembrar de algo entre uma execução e outra, usa-se `st.session_state`.

### Funções de app.py

**`formatar_reais`, `formatar_percentual`, `formatar_data`**: deixam os valores no padrão brasileiro. A formatação fica só na tela; no banco os valores continuam números.

**`mostrar_tabela`**: um dicionário diz o título e o formato de cada coluna, e serve para todas as tabelas. Alternativa: formatar tabela por tabela, repetindo código. Consequência: como viram texto, clicar no título ordena em ordem alfabética.

**`importar`**: a sequência ler → limpar → gravar, em três linhas que usam os módulos prontos. A interface não sabe como limpar nem gravar.

**`mostrar_relatorio`**: resumo do que foi gravado e, em uma caixa que abre, o que a limpeza descartou.

**`barra_lateral`**: upload e botões. A importação só acontece no clique do botão. Alternativa: importar assim que o arquivo é escolhido, mas como o script roda a cada clique, ele seria regravado toda hora e voltaria logo depois de "Limpar banco". Apagar exige marcar uma caixa antes.

**`escolher_periodo`**: dois campos de data limitados ao que existe no banco. `st.stop()` interrompe a execução quando o período é inválido.

**`aba_categorias`, `aba_variacoes`, `aba_evolucao`, `aba_outliers`**: cada uma chama sua consulta e mostra gráfico ou tabela, com aviso quando não há resultado.

**`main`**: monta a página. Com o banco vazio, mostra uma orientação e para ali.

### .streamlit/config.toml
`address = "localhost"` faz o app aceitar só o próprio computador; sem isso, outros aparelhos da rede conseguiriam abrir. `gatherUsageStats = false` desliga o envio de estatísticas.

### Mudança em banco.py
A variável de ambiente `MONITOR_PRECOS_DB` permite apontar para outro arquivo de banco, para testar sem mexer nos seus dados.

## Etapa 5: testes com pytest

Um teste é uma função que chama o código e afirma (`assert`) qual deve ser o resultado. Se uma mudança futura quebrar algo, o teste avisa. Para rodar: `python -m pytest`.

### Peças do pytest
- Arquivos e funções começam com `test_`, e assim são encontrados.
- **`parametrize`**: roda o mesmo teste com várias entradas. Alternativa: uma função para cada caso.
- **`fixture`**: prepara algo que o teste pede pelo nome do parâmetro.
- **`pytest.raises`**: passa só se o erro esperado acontecer.
- **`pytest.ini`**: indica a pasta dos testes e permite importar `monitor_precos`.

### conftest.py
**`PRECOS`**: poucos dados, fáceis de calcular de cabeça. O CSV de exemplo é ruim para testar, porque não se sabe o resultado certo sem calcular de novo.
**`montar_tabela`**: cria o `DataFrame`.
**`conexao`**: banco `:memory:`, que existe só na memória, novo em cada teste. Assim um teste não interfere no outro.
**`com_dados`**: o mesmo banco já preenchido.

### test_limpeza.py
`tabela` monta a entrada. `test_converter_preco`, `test_converter_data_em_varios_formatos`, `test_converter_data_invalida` e `test_limpar_texto` testam as conversões, incluindo o que deve ser recusado. Os demais testam `limpar`: contagem dos descartes, duplicatas e grafia, categoria herdada, arquivo sem categoria nenhuma e arquivo sem linha válida.

### test_ingestao.py
`enviado` imita o upload com um `BytesIO` (arquivo na memória). Os testes cobrem codificações, separadores, colunas extras, Excel, separador sobrando e arquivos com problema.

### test_banco.py
`categoria_de` consulta a categoria de um produto. Os testes cobrem reenvio sem duplicar, atualização de preço, regras de categoria, transação (erro no meio não grava nada) e limpeza do banco.

### test_consultas.py
Confere cada indicador com valores calculados à mão, o filtro de período, o mínimo de registros do outlier e o banco vazio.

A interface (`app.py`) não tem teste automático; ela foi conferida abrindo no navegador.

### Os dois erros que os testes encontraram
Quando uma linha do CSV tinha mais campos que o cabeçalho, o pandas deslocava as colunas sem avisar. Correções em `ingestao.py`: `index_col=False` impede o deslocamento quando sobra um separador no fim; `_conferir_quantidade_de_campos` usa o módulo `csv` para recusar linhas com dados sobrando, em vez de cortá-los. Essa é a principal razão para testar: o erro não aparecia com o arquivo de exemplo.

## Etapa 6: documentação e prints

**README.md** é a página inicial do projeto no GitHub: diz o que ele faz, o problema, como rodar e mostra as telas.

**requirements-dev.txt** tem o Playwright, usado só para os prints. Quem vai apenas usar o app não precisa baixá-lo.

### scripts/capturar_telas.py
**`TELAS`**: qual aba fotografar e com que altura de janela. **`esperar_servidor`**: pergunta repetidas vezes se o Streamlit já subiu. **`fotografar`**: abre um navegador sem janela, envia o CSV de exemplo, clica em cada aba e salva a imagem. **`main`**: cria um banco temporário, liga o Streamlit, chama `fotografar` e desliga o servidor mesmo se algo falhar. Alternativa: capturar à mão, e repetir a cada mudança na tela.

## Para a entrevista

- **O projeto em um minuto:** o problema, o caminho dos dados (arquivo → limpeza → banco → consultas → tela) e um resultado.
- **Por que separar em módulos:** cada parte pode ser testada e trocada sozinha.
- **Limpeza:** como tratou datas, moeda, nulos e duplicatas, e por que descartar em vez de preencher preço.
- **Modelagem:** três tabelas, chaves primária e estrangeira, normalização, `UNIQUE`.
- **SQL:** diferença entre `WHERE` e `HAVING`, `JOIN`, `GROUP BY`, e função de janela contra `GROUP BY`. Saiba explicar `ROW_NUMBER` e `LAG`.
- **Segurança:** consultas parametrizadas contra injeção de SQL.
- **Transação:** ou grava tudo, ou nada.
- **Decisões:** `sqlite3` em vez de SQLAlchemy, preço em centavos, mediana em vez de média nos outliers.
- **Testes:** o que é uma fixture e o erro de colunas deslocadas que eles encontraram.
- **Limitações:** um usuário por vez, sem loja ou moeda diferente, outlier confunde alta real grande, gravação linha a linha é lenta para arquivos enormes, a interface não tem teste automático.
