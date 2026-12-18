"""Gera a planilha-resumo em Excel, já formatada e com gráfico nativo."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .indicadores import Indicadores
from .limpeza import Resultado

MOEDA = '"R$" #,##0.00'
INTEIRO = "#,##0"
PERCENTUAL = "0.0%"
DATA = "dd/mm/yyyy"
CABECALHO = PatternFill("solid", fgColor="1F3A5F")
LINHA = Border(bottom=Side(style="thin", color="E3E3E3"))


def _tabela(ws: Worksheet, df: pd.DataFrame, formatos: dict[str, str], linha_inicial: int = 1) -> None:
    for c, nome in enumerate(df.columns, start=1):
        celula = ws.cell(row=linha_inicial, column=c, value=nome)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = CABECALHO
        celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r, registro in enumerate(df.itertuples(index=False), start=linha_inicial + 1):
        for c, valor in enumerate(registro, start=1):
            if isinstance(valor, pd.Timestamp):
                valor = valor.to_pydatetime()
            celula = ws.cell(row=r, column=c, value=None if pd.isna(valor) else valor)
            celula.border = LINHA
            formato = formatos.get(df.columns[c - 1])
            if formato:
                celula.number_format = formato
    for c, nome in enumerate(df.columns, start=1):
        maior = max([len(str(nome))] + [len(str(v)) for v in df.iloc[:200, c - 1]])
        ws.column_dimensions[get_column_letter(c)].width = min(max(12, maior + 3), 42)
    ws.freeze_panes = ws.cell(row=linha_inicial + 1, column=1)
    if len(df):
        ws.auto_filter.ref = f"A{linha_inicial}:{get_column_letter(len(df.columns))}{linha_inicial + len(df)}"


def gerar(ind: Indicadores, res: Resultado, destino: Path) -> Path:
    wb = Workbook()

    # Resumo
    ws = wb.active
    ws.title = "Resumo"
    ws["A1"] = "Resumo de vendas (dados fictícios)"
    ws["A1"].font = Font(bold=True, size=14)
    resumo = [
        ("Faturamento", ind.faturamento, MOEDA),
        ("Pedidos faturados", ind.pedidos, INTEIRO),
        ("Ticket médio", ind.ticket_medio, MOEDA),
        ("Itens vendidos", ind.itens_vendidos, INTEIRO),
        ("Pedidos cancelados ou devolvidos", ind.taxa_cancelamento, PERCENTUAL),
        ("Variação do último mês", ind.crescimento_ultimo_mes, PERCENTUAL),
        ("Linhas lidas da planilha", res.linhas_lidas, INTEIRO),
        ("Linhas usadas", len(res.vendas), INTEIRO),
        ("Valores corrigidos automaticamente", res.total_corrigido, INTEIRO),
        ("Linhas descartadas", len(res.descartes), INTEIRO),
    ]
    for i, (rotulo, valor, formato) in enumerate(resumo, start=3):
        ws.cell(row=i, column=1, value=rotulo).border = LINHA
        celula = ws.cell(row=i, column=2, value=valor)
        celula.number_format = formato
        celula.font = Font(bold=True)
        celula.border = LINHA
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 20

    # Mensal + gráfico nativo do Excel
    ws = wb.create_sheet("Mensal")
    mensal = ind.mensal[["rotulo", "faturamento", "pedidos", "ticket_medio", "variacao"]].rename(columns={
        "rotulo": "Mês", "faturamento": "Faturamento", "pedidos": "Pedidos",
        "ticket_medio": "Ticket médio", "variacao": "Variação"})
    _tabela(ws, mensal, {"Faturamento": MOEDA, "Pedidos": INTEIRO, "Ticket médio": MOEDA, "Variação": PERCENTUAL})
    grafico = BarChart()
    grafico.title = "Faturamento por mês"
    grafico.legend = None
    grafico.height, grafico.width = 8, 18
    grafico.add_data(Reference(ws, min_col=2, min_row=1, max_row=len(mensal) + 1), titles_from_data=True)
    grafico.set_categories(Reference(ws, min_col=1, min_row=2, max_row=len(mensal) + 1))
    grafico.y_axis.numFmt = '"R$" #,##0'
    ws.add_chart(grafico, "H2")

    produtos = ind.produtos.rename(columns={
        "produto": "Produto", "categoria": "Categoria", "faturamento": "Faturamento",
        "quantidade": "Quantidade", "classe_abc": "Classe ABC", "participacao": "Participação"})
    _tabela(wb.create_sheet("Produtos (ABC)"), produtos,
            {"Faturamento": MOEDA, "Quantidade": INTEIRO, "Participação": PERCENTUAL})

    vendedores = ind.vendedores.rename(columns={
        "vendedor": "Vendedor", "faturamento": "Faturamento", "pedidos": "Pedidos",
        "ticket_medio": "Ticket médio", "taxa_cancelamento": "Cancelados/devolvidos"})
    _tabela(wb.create_sheet("Vendedores"), vendedores,
            {"Faturamento": MOEDA, "Pedidos": INTEIRO, "Ticket médio": MOEDA, "Cancelados/devolvidos": PERCENTUAL})

    ufs = ind.ufs.rename(columns={"uf": "UF", "faturamento": "Faturamento", "pedidos": "Pedidos", "clientes": "Clientes"})
    _tabela(wb.create_sheet("Estados"), ufs, {"Faturamento": MOEDA, "Pedidos": INTEIRO, "Clientes": INTEIRO})

    descartes = res.descartes.rename(columns={
        "linha_planilha": "Linha na planilha original", "pedido": "Pedido", "produto": "Produto", "motivo": "Motivo"})
    _tabela(wb.create_sheet("Linhas descartadas"), descartes, {})

    limpos = res.vendas.drop(columns=["linha_planilha"]).rename(columns={
        "data": "Data", "pedido": "Pedido", "cliente": "Cliente", "vendedor": "Vendedor", "uf": "UF",
        "categoria": "Categoria", "produto": "Produto", "quantidade": "Quantidade",
        "preco_unitario": "Preço unitário", "desconto": "Desconto", "status": "Status",
        "valor_bruto": "Valor bruto", "valor_liquido": "Valor líquido"})
    limpos["Status"] = limpos["Status"].str.capitalize()
    _tabela(wb.create_sheet("Dados limpos"), limpos, {
        "Data": DATA, "Quantidade": INTEIRO, "Preço unitário": MOEDA, "Desconto": "0%",
        "Valor bruto": MOEDA, "Valor líquido": MOEDA})

    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return destino
