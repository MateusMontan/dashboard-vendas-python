import pandas as pd

from painel_vendas.destaques import (
    nome_mes, resumo_mensal, sparkline_svg, titulo_abc, titulo_categorias, titulo_ufs, variacao,
)


def _mensal(valores, inicio="2026-01"):
    meses = pd.period_range(inicio, periods=len(valores), freq="M")
    return pd.DataFrame({"mes": meses, "faturamento": [float(v) for v in valores]})


def test_nome_mes_por_extenso():
    assert nome_mes(pd.Period("2026-03")) == "março de 2026"


def test_resumo_mensal_aponta_o_pico_e_a_media():
    r = resumo_mensal(_mensal([100, 300, 200]))
    assert r["posicao_pico"] == 1
    assert r["media"] == 200
    assert r["titulo"] == "Fevereiro de 2026 foi o melhor mês: R$ 300, 50% acima da média mensal"


def test_resumo_mensal_com_um_unico_mes():
    r = resumo_mensal(_mensal([1500]))
    assert r["posicao_pico"] == 0
    assert "único mês" in r["titulo"] and "R$ 1.500" in r["titulo"]


def test_resumo_mensal_estavel_nao_inventa_pico():
    assert "estável" in resumo_mensal(_mensal([100, 100, 100]))["titulo"]


def test_variacao_tem_sinal_e_direcao():
    assert variacao(0.05)["direcao"] == "alta" and variacao(0.05)["texto"] == "+5,0%"
    assert variacao(-0.091)["direcao"] == "queda" and variacao(-0.091)["texto"].startswith("-9,1")
    assert variacao(None)["direcao"] == "nenhuma"
    assert variacao(0.0)["direcao"] == "estavel"


def test_titulos_de_categoria_estado_e_abc():
    cats = pd.DataFrame({"categoria": ["Pintura", "Elétrica"], "participacao": [0.6, 0.4]})
    assert titulo_categorias(cats) == "Pintura lidera, com 60% do faturamento"
    assert titulo_categorias(cats.iloc[:1]) == "Todo o faturamento vem de Pintura"
    ufs = pd.DataFrame({"uf": ["MG", "SP"], "faturamento": [75.0, 25.0]})
    assert titulo_ufs(ufs) == "MG concentra 75% do faturamento"
    produtos = pd.DataFrame({"classe_abc": ["A", "A", "B", "C"], "participacao": [0.5, 0.35, 0.1, 0.05]})
    assert titulo_abc(produtos) == "2 de 4 produtos (50%) respondem por 85% do faturamento"
    assert "único produto" in titulo_abc(produtos.iloc[:1])


def test_sparkline_so_existe_com_dois_pontos_ou_mais():
    assert sparkline_svg([10.0], "x") == ""
    svg = sparkline_svg([10.0, 30.0, 20.0], "Faturamento mensal")
    assert svg.startswith("<svg") and 'aria-label="Faturamento mensal"' in svg


def _html(linhas, tmp_path):
    from painel_vendas.indicadores import calcular
    from painel_vendas.limpeza import limpar
    from painel_vendas.relatorio_html import gerar

    def venda(data, pedido, produto, valor):
        return {"Data": pd.Timestamp(data), "Pedido": pedido, "Cliente": f"Cliente {pedido}", "Vendedor": "Ana Ribeiro",
                "UF": "MG", "Categoria": "Geral", "Produto": produto, "Quantidade": 1,
                "Preço unitário": valor, "Desconto": 0, "Status": "Faturado"}

    res = limpar(pd.DataFrame([venda(*l) for l in linhas]))
    destino = gerar(calcular(res.vendas), res, tmp_path / "p.html")
    return destino.read_text(encoding="utf-8")


def test_painel_com_um_unico_mes_continua_correto(tmp_path):
    pagina = _html([("2026-03-10", 1, "A", 100), ("2026-03-11", 2, "B", 50)], tmp_path)
    assert "único mês da planilha" in pagina
    assert "sem mês anterior para comparar" in pagina
    assert "<svg class=\"spark\"" not in pagina  # sem tendência para desenhar


def test_painel_com_varios_meses_mostra_pico_e_variacao(tmp_path):
    pagina = _html([("2026-01-10", 1, "A", 100), ("2026-02-10", 2, "A", 300), ("2026-03-10", 3, "A", 150)], tmp_path)
    assert "Fevereiro de 2026 foi o melhor mês" in pagina
    assert "variacao queda" in pagina and "-50,0%" in pagina
    assert 'class="spark"' in pagina
