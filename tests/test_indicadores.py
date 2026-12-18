import pandas as pd
import pytest

from painel_vendas.indicadores import calcular, curva_abc
from painel_vendas.limpeza import limpar


def venda(data, pedido, produto, valor, status="Faturado", vendedor="Ana Ribeiro", uf="MG"):
    return {
        "Data": pd.Timestamp(data), "Pedido": pedido, "Cliente": f"Cliente {pedido}", "Vendedor": vendedor,
        "UF": uf, "Categoria": "Geral", "Produto": produto, "Quantidade": 1,
        "Preço unitário": valor, "Desconto": 0, "Status": status,
    }


@pytest.fixture
def indicadores():
    vendas = pd.DataFrame([
        venda("2026-01-10", 1, "A", 100), venda("2026-01-10", 1, "B", 50),
        venda("2026-01-20", 2, "A", 150, vendedor="Bruno Teixeira", uf="SP"),
        venda("2026-02-05", 3, "C", 300),
        venda("2026-02-06", 4, "A", 999, status="Cancelado", vendedor="Bruno Teixeira"),
    ])
    return calcular(limpar(vendas).vendas)


def test_totais_ignoram_pedidos_cancelados(indicadores):
    assert indicadores.faturamento == 600
    assert indicadores.pedidos == 3
    assert indicadores.ticket_medio == 200
    assert indicadores.taxa_cancelamento == pytest.approx(0.25)


def test_mensal_e_variacao(indicadores):
    m = indicadores.mensal
    assert m["rotulo"].tolist() == ["jan/26", "fev/26"]
    assert m["faturamento"].tolist() == [300, 300]
    assert indicadores.crescimento_ultimo_mes == 0


def test_vendedores_com_taxa_de_cancelamento(indicadores):
    v = indicadores.vendedores.set_index("vendedor")
    assert v.loc["Bruno Teixeira", "faturamento"] == 150
    assert v.loc["Bruno Teixeira", "taxa_cancelamento"] == pytest.approx(0.5)
    assert v.loc["Ana Ribeiro", "taxa_cancelamento"] == 0


def test_curva_abc():
    faturamento = pd.Series({"p1": 700, "p2": 150, "p3": 100, "p4": 50})
    assert curva_abc(faturamento).to_dict() == {"p1": "A", "p2": "A", "p3": "B", "p4": "C"}


def test_sem_vendas_validas_gera_erro_claro():
    with pytest.raises(ValueError, match="Não há vendas"):
        calcular(pd.DataFrame())
