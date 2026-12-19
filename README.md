# Painel de vendas em Python: da planilha Excel ao dashboard

Script em Python que lê uma planilha de vendas, **corrige e valida os dados**, calcula os indicadores e gera dois arquivos:

- **um dashboard interativo em HTML**, que abre em qualquer navegador e pode ser publicado de graça;
- **uma planilha-resumo em Excel**, já formatada, com gráfico, curva ABC e a lista das linhas descartadas.

Projeto de portfólio: a empresa ("Distribuidora Exemplo") e todas as vendas são **fictícias**, geradas por `gerar_dados.py`.

![Painel](prints/painel.png)

## Proposta e documentação

- [Slide de proposta (PDF)](propostas/slide-proposta.pdf): resumo de uma página para apresentar ao cliente.
- [Documento "como funciona" (PDF)](propostas/documento-como-funciona.pdf): explicação detalhada do que o projeto faz, como funciona e o que o cliente precisa fornecer.

## O que ele faz

**1. Limpa a planilha.** Planilhas de verdade chegam bagunçadas, e a de exemplo foi gerada assim de propósito:

| Problema na planilha | O que o script faz |
|---|---|
| Data escrita como texto (`05/03/2026`) | converte para data |
| Preço como `R$ 1.234,56` | converte para número |
| `  ANA RIBEIRO ` e `Ana Ribeiro` | padroniza o nome |
| UF `mg ` | vira `MG` |
| Linha repetida | descarta |
| Quantidade vazia, preço zero, data ou status inválidos | descarta |

Tudo o que foi corrigido ou descartado é contado e aparece no painel. As linhas descartadas vão para uma aba própria da planilha-resumo, com o número da linha na planilha original, para o cliente conferir.

**2. Calcula os indicadores:** faturamento líquido (com desconto, só pedidos faturados), pedidos, ticket médio, variação mês a mês, taxa de cancelamento e devolução, ranking por vendedor e por estado, participação por categoria e **curva ABC** dos produtos.

**3. Gera as saídas:**

- `docs/index.html`: dashboard com o faturamento em destaque (com mini gráfico mensal), variação do último mês com seta e sinal, e gráficos interativos (Plotly) cujos títulos dizem o achado, calculado dos dados: mês de pico com linha de média, líder por categoria e por estado, e curva ABC com a linha de % acumulado. Tem tabela do faturamento mensal e, no celular, os cartões ficam em duas colunas e a tabela de vendedores vira uma lista, sem rolagem lateral.
- `saida/resumo.xlsx`: abas Resumo, Mensal (com gráfico nativo do Excel), Produtos (ABC), Vendedores, Estados, Linhas descartadas e Dados limpos. Tem formato de moeda e percentual, filtros e cabeçalho fixo.

| Celular | Qualidade dos dados |
|---|---|
| ![Celular](prints/celular.png) | O painel mostra quantas linhas foram lidas, usadas, corrigidas e descartadas, e por quê. |

## Como usar

Requer Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt

python gerar_dados.py                          # cria dados/vendas.xlsx (opcional: já vem no repositório)
python -m painel_vendas dados/vendas.xlsx      # gera docs/index.html e saida/resumo.xlsx
```

Para usar outra planilha, troque o caminho do arquivo. Também dá para escolher onde salvar e o nome da empresa:

```bash
python -m painel_vendas minhas_vendas.xlsx --html painel.html --excel resumo.xlsx --empresa "Minha Loja"
```

A planilha precisa ter as colunas: Data, Pedido, Cliente, Vendedor, UF, Categoria, Produto, Quantidade, Preço unitário, Desconto e Status (Faturado, Cancelado ou Devolvido). Se faltar alguma, o script avisa qual.

## Testes

```bash
pytest
```

São 34 testes: títulos e destaques do painel (inclusive com um único mês), conversões de data e moeda, correções e descartes (com a linha original), cálculo dos indicadores, curva ABC e geração completa do HTML e do Excel.

## Estrutura

| Arquivo | Função |
|---|---|
| `painel_vendas/limpeza.py` | leitura, validação e correção dos dados |
| `painel_vendas/indicadores.py` | cálculos (pandas) |
| `painel_vendas/relatorio_html.py` | dashboard em HTML (Plotly) |
| `painel_vendas/planilha.py` | planilha-resumo (openpyxl) |
| `gerar_dados.py` | gera a planilha fictícia de exemplo |
| `tests/` | testes (pytest) |
