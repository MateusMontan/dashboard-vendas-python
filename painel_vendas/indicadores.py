"""Cálculo dos indicadores a partir das vendas já limpas."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


@dataclass
class Indicadores:
    faturamento: float
    pedidos: int
    ticket_medio: float
    itens_vendidos: int
    taxa_cancelamento: float
    crescimento_ultimo_mes: float | None
    mensal: pd.DataFrame
    categorias: pd.DataFrame
    produtos: pd.DataFrame
    vendedores: pd.DataFrame
    ufs: pd.DataFrame


def rotulo_mes(periodo: pd.Period) -> str:
    return f"{MESES[periodo.month - 1]}/{str(periodo.year)[2:]}"


def curva_abc(faturamento: pd.Series) -> pd.Series:
    """Classe A: produtos que somam até 80% do faturamento; B: até 95%; C: o resto."""
    ordenado = faturamento.sort_values(ascending=False)
    acumulado_antes = ordenado.cumsum().shift(fill_value=0) / ordenado.sum()
    classes = pd.cut(acumulado_antes, bins=[-0.01, 0.80, 0.95, 1.0], labels=["A", "B", "C"], right=False)
    return classes.astype(str).reindex(faturamento.index)


def calcular(vendas: pd.DataFrame) -> Indicadores:
    if vendas.empty:
        raise ValueError("Não há vendas válidas para calcular os indicadores.")

    faturadas = vendas[vendas["status"] == "faturado"]
    pedidos_por_status = vendas.groupby("pedido")["status"].first()

    mensal = (
        faturadas.assign(mes=faturadas["data"].dt.to_period("M"))
        .groupby("mes")
        .agg(faturamento=("valor_liquido", "sum"), pedidos=("pedido", "nunique"))
        .reset_index()
    )
    mensal["ticket_medio"] = mensal["faturamento"] / mensal["pedidos"]
    mensal["variacao"] = mensal["faturamento"].pct_change()
    mensal["rotulo"] = mensal["mes"].map(rotulo_mes)

    categorias = (
        faturadas.groupby("categoria", as_index=False)["valor_liquido"].sum()
        .rename(columns={"valor_liquido": "faturamento"})
        .sort_values("faturamento", ascending=False, ignore_index=True)
    )
    categorias["participacao"] = categorias["faturamento"] / categorias["faturamento"].sum()

    produtos = (
        faturadas.groupby(["produto", "categoria"], as_index=False)
        .agg(faturamento=("valor_liquido", "sum"), quantidade=("quantidade", "sum"))
        .sort_values("faturamento", ascending=False, ignore_index=True)
    )
    produtos["classe_abc"] = curva_abc(produtos["faturamento"])
    produtos["participacao"] = produtos["faturamento"] / produtos["faturamento"].sum()

    todos_pedidos = vendas.groupby(["vendedor"])["pedido"].nunique()
    cancelados = vendas[vendas["status"] != "faturado"].groupby("vendedor")["pedido"].nunique()
    vendedores = (
        faturadas.groupby("vendedor")
        .agg(faturamento=("valor_liquido", "sum"), pedidos=("pedido", "nunique"))
        .assign(
            ticket_medio=lambda d: d["faturamento"] / d["pedidos"],
            taxa_cancelamento=(cancelados.reindex(todos_pedidos.index, fill_value=0) / todos_pedidos),
        )
        .sort_values("faturamento", ascending=False)
        .reset_index()
    )

    ufs = (
        faturadas.groupby("uf", as_index=False)
        .agg(faturamento=("valor_liquido", "sum"), pedidos=("pedido", "nunique"), clientes=("cliente", "nunique"))
        .sort_values("faturamento", ascending=False, ignore_index=True)
    )

    faturamento = float(faturadas["valor_liquido"].sum())
    pedidos = int(faturadas["pedido"].nunique())
    crescimento = mensal["variacao"].iloc[-1] if len(mensal) > 1 else None

    return Indicadores(
        faturamento=round(faturamento, 2),
        pedidos=pedidos,
        ticket_medio=round(faturamento / pedidos, 2) if pedidos else 0.0,
        itens_vendidos=int(faturadas["quantidade"].sum()),
        taxa_cancelamento=float((pedidos_por_status != "faturado").mean()),
        crescimento_ultimo_mes=None if crescimento is None or pd.isna(crescimento) else float(crescimento),
        mensal=mensal,
        categorias=categorias,
        produtos=produtos,
        vendedores=vendedores,
        ufs=ufs,
    )
