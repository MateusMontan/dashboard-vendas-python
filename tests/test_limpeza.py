from datetime import date, datetime

import pandas as pd
import pytest

from painel_vendas.limpeza import converter_data, converter_moeda, limpar, normalizar_nome


def linha(**campos):
    base = {
        "Data": datetime(2026, 3, 10), "Pedido": 1, "Cliente": "Cliente 001", "Vendedor": "Ana Ribeiro",
        "UF": "MG", "Categoria": "Pintura", "Produto": "Trena 5m", "Quantidade": 2,
        "Preço unitário": 10.0, "Desconto": 0.0, "Status": "Faturado",
    }
    return base | campos


@pytest.mark.parametrize("entrada, esperado", [
    (1234.5, 1234.5), ("R$ 1.234,56", 1234.56), ("1234,5", 1234.5), (" 89,90 ", 89.9),
    ("12.5", 12.5), (None, None), (float("nan"), None), ("", None),
])
def test_converter_moeda(entrada, esperado):
    assert converter_moeda(entrada) == esperado


@pytest.mark.parametrize("entrada, esperado", [
    (datetime(2026, 1, 5, 14, 30), date(2026, 1, 5)), ("05/01/2026", date(2026, 1, 5)),
    ("2026-01-05", date(2026, 1, 5)), ("31/02/2026", None), ("ontem", None), (None, None),
])
def test_converter_data(entrada, esperado):
    assert converter_data(entrada) == esperado


def test_normalizar_nome():
    assert normalizar_nome("  ANA   RIBEIRO ") == "Ana Ribeiro"
    assert normalizar_nome("maria DA silva") == "Maria da Silva"


def test_corrige_e_registra_os_valores_fora_do_padrao():
    bruto = pd.DataFrame([
        linha(Data="10/03/2026", **{"Preço unitário": "R$ 1.000,00"}),
        linha(Pedido=2, Vendedor=" ANA RIBEIRO ", UF="mg "),
    ])
    r = limpar(bruto)
    assert len(r.vendas) == 2
    assert r.vendas["preco_unitario"].tolist() == [1000.0, 10.0]
    assert set(r.vendas["vendedor"]) == {"Ana Ribeiro"}
    assert set(r.vendas["uf"]) == {"MG"}
    assert r.correcoes == {
        "Datas escritas como texto": 1, "Preços com R$ ou vírgula": 1,
        "Nomes com espaços ou maiúsculas fora do padrão": 1, "UF em minúsculas ou com espaços": 1,
    }


def test_descarta_linhas_invalidas_e_informa_a_linha_original():
    bruto = pd.DataFrame([
        linha(),
        linha(),                                  # duplicada
        linha(Pedido=3, Quantidade=None),
        linha(Pedido=4, Data="sem data"),
        linha(Pedido=5, **{"Preço unitário": 0}),
        linha(Pedido=6, Status="Orçamento"),
    ])
    r = limpar(bruto)
    assert len(r.vendas) == 1
    motivos = dict(zip(r.descartes["linha_planilha"], r.descartes["motivo"]))
    assert motivos == {
        3: "Linha duplicada", 4: "Quantidade vazia ou zero", 5: "Data inválida",
        6: "Preço vazio ou zero", 7: "Status desconhecido",
    }


def test_calcula_valor_liquido_com_desconto():
    r = limpar(pd.DataFrame([linha(Quantidade=3, Desconto=0.1, **{"Preço unitário": 100})]))
    assert r.vendas.loc[0, "valor_bruto"] == 300
    assert r.vendas.loc[0, "valor_liquido"] == 270


def test_avisa_quando_falta_coluna():
    with pytest.raises(ValueError, match="Quantidade"):
        limpar(pd.DataFrame([linha()]).drop(columns=["Quantidade"]))
