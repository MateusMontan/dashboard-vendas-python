from openpyxl import load_workbook

from gerar_dados import gerar
from painel_vendas.__main__ import main


def test_gera_dashboard_e_planilha(tmp_path, capsys):
    planilha = gerar(tmp_path / "vendas.xlsx")
    html, excel = tmp_path / "painel.html", tmp_path / "resumo.xlsx"

    assert main([str(planilha), "--html", str(html), "--excel", str(excel)]) == 0

    pagina = html.read_text(encoding="utf-8")
    assert "Painel de vendas" in pagina and "Curva ABC" in pagina and "dados fictícios" in pagina
    wb = load_workbook(excel)
    assert wb.sheetnames == ["Resumo", "Mensal", "Produtos (ABC)", "Vendedores", "Estados", "Linhas descartadas", "Dados limpos"]
    assert wb["Mensal"]._charts, "a aba Mensal deve ter um gráfico"
    assert wb["Linhas descartadas"].max_row == 1 + 37
    assert "Faturamento" in capsys.readouterr().out
