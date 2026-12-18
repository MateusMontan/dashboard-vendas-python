"""Gera o dashboard interativo (um único arquivo HTML) com Plotly."""

from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path

import plotly.graph_objects as go
from plotly.offline import get_plotlyjs_version

from .formatos import moeda, numero, percentual
from .indicadores import Indicadores
from .limpeza import Resultado

AZUL = "#257de0"
CLASSES_ABC = {"A": "#257de0", "B": "#f47230", "C": "#00b894"}
TEXTO = "#191919"
TEXTO_SECUNDARIO = "#666666"
GRADE = "#ececec"


def _layout(fig: go.Figure, altura: int = 320, **extra) -> go.Figure:
    fig.update_layout(
        height=altura,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", size=13, color=TEXTO_SECUNDARIO),
        separators=",.",
        bargap=0.25,
        hoverlabel=dict(bgcolor="white", bordercolor=GRADE, font=dict(color=TEXTO, size=13)),
        **({"showlegend": False} | extra),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRADE, ticks="", automargin=True)
    fig.update_yaxes(gridcolor=GRADE, zeroline=False, automargin=True)
    return fig


def grafico_mensal(ind: Indicadores) -> go.Figure:
    m = ind.mensal
    fig = go.Figure(go.Bar(
        x=m["rotulo"], y=m["faturamento"], marker=dict(color=AZUL, cornerradius=4),
        customdata=list(zip(m["pedidos"], m["ticket_medio"], m["variacao"].fillna(0))),
        hovertemplate="<b>%{x}</b><br>Faturamento: R$ %{y:,.2f}<br>Pedidos: %{customdata[0]}"
                      "<br>Ticket médio: R$ %{customdata[1]:,.2f}<br>Variação: %{customdata[2]:+.1%}<extra></extra>",
    ))
    return _layout(fig, yaxis=dict(tickprefix="R$ ", tickformat="~s"))


def grafico_categorias(ind: Indicadores) -> go.Figure:
    c = ind.categorias.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=c["faturamento"], y=c["categoria"], orientation="h", marker=dict(color=AZUL, cornerradius=4),
        text=[percentual(p, 0) for p in c["participacao"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=TEXTO),
        hovertemplate="<b>%{y}</b><br>R$ %{x:,.2f}<extra></extra>",
    ))
    _layout(fig, altura=280, xaxis=dict(tickprefix="R$ ", tickformat="~s", showgrid=True, gridcolor=GRADE),
            yaxis=dict(showgrid=False, ticksuffix="  "))
    return fig.update_layout(margin=dict(r=44))


def grafico_abc(ind: Indicadores) -> go.Figure:
    fig = go.Figure()
    p = ind.produtos.iloc[::-1]
    for classe, cor in CLASSES_ABC.items():
        parte = p[p["classe_abc"] == classe]
        fig.add_bar(
            x=parte["faturamento"], y=parte["produto"], orientation="h", name=f"Classe {classe}",
            marker=dict(color=cor, cornerradius=4), customdata=parte[["categoria", "participacao"]],
            hovertemplate="<b>%{y}</b><br>%{customdata[0]}<br>R$ %{x:,.2f} (%{customdata[1]:.1%})"
                          f"<br>Classe {classe}<extra></extra>",
        )
    return _layout(
        fig, altura=520, showlegend=True,
        legend=dict(orientation="h", x=0, y=1.06, font=dict(color=TEXTO)),
        xaxis=dict(tickprefix="R$ ", tickformat="~s", showgrid=True, gridcolor=GRADE),
        yaxis=dict(showgrid=False, ticksuffix="  ", categoryorder="array", categoryarray=list(p["produto"])),
    )


def grafico_ufs(ind: Indicadores) -> go.Figure:
    u = ind.ufs
    fig = go.Figure(go.Bar(
        x=u["uf"], y=u["faturamento"], marker=dict(color=AZUL, cornerradius=4),
        customdata=u[["pedidos", "clientes"]],
        hovertemplate="<b>%{x}</b><br>R$ %{y:,.2f}<br>%{customdata[0]} pedidos · %{customdata[1]} clientes<extra></extra>",
    ))
    return _layout(fig, altura=280, yaxis=dict(tickprefix="R$ ", tickformat="~s"))


def _div(fig: go.Figure, rotulo: str) -> str:
    html = fig.to_html(full_html=False, include_plotlyjs=False,
                       config={"displayModeBar": False, "responsive": True})
    return f'<div role="img" aria-label="{escape(rotulo)}">{html}</div>'


def _cartao(titulo: str, valor: str, detalhe: str = "") -> str:
    return (f'<div class="cartao"><span class="rotulo">{escape(titulo)}</span>'
            f'<strong>{escape(valor)}</strong><span class="detalhe">{escape(detalhe)}</span></div>')


def _tabela(cabecalho: list[str], linhas: list[list[str]], numericas: set[int]) -> str:
    th = "".join(f'<th class="{"num" if i in numericas else ""}">{escape(c)}</th>' for i, c in enumerate(cabecalho))
    trs = "".join(
        "<tr>" + "".join(f'<td class="{"num" if i in numericas else ""}">{escape(v)}</td>' for i, v in enumerate(l)) + "</tr>"
        for l in linhas
    )
    return f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>"


def gerar(ind: Indicadores, res: Resultado, destino: Path, empresa: str = "Distribuidora Exemplo") -> Path:
    inicio = res.vendas["data"].min().strftime("%d/%m/%Y")
    fim = res.vendas["data"].max().strftime("%d/%m/%Y")
    ultimo = ind.mensal.iloc[-1]

    cartoes = "".join([
        _cartao("Faturamento", moeda(ind.faturamento, 0), "pedidos faturados, já com desconto"),
        _cartao("Pedidos faturados", numero(ind.pedidos), f"{numero(ind.itens_vendidos)} itens vendidos"),
        _cartao("Ticket médio", moeda(ind.ticket_medio), "faturamento ÷ pedidos"),
        _cartao(f"Último mês ({ultimo['rotulo']})", moeda(float(ultimo["faturamento"]), 0),
                f"{percentual(ind.crescimento_ultimo_mes, sinal=True)} em relação ao mês anterior"),
        _cartao("Cancelados ou devolvidos", percentual(ind.taxa_cancelamento), "dos pedidos do período"),
    ])

    vendedores = _tabela(
        ["Vendedor", "Faturamento", "Pedidos", "Ticket médio", "Cancelados/devolvidos"],
        [[v.vendedor, moeda(v.faturamento), numero(v.pedidos), moeda(v.ticket_medio), percentual(v.taxa_cancelamento)]
         for v in ind.vendedores.itertuples()],
        {1, 2, 3, 4},
    )
    mensal = _tabela(
        ["Mês", "Faturamento", "Pedidos", "Ticket médio", "Variação"],
        [[m.rotulo, moeda(m.faturamento), numero(m.pedidos), moeda(m.ticket_medio),
          percentual(None if m.Index == 0 else m.variacao, sinal=True)] for m in ind.mensal.itertuples()],
        {1, 2, 3, 4},
    )
    correcoes = "".join(f"<li>{escape(n)}: <strong>{numero(q)}</strong></li>" for n, q in res.correcoes.items())
    motivos = res.descartes["motivo"].value_counts()
    descartes = "".join(f"<li>{escape(m)}: <strong>{numero(q)}</strong></li>" for m, q in motivos.items())

    plotly_js = f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js"
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel de vendas · {escape(empresa)}</title>
<meta name="description" content="Dashboard de vendas gerado em Python a partir de uma planilha Excel (dados fictícios).">
<script src="{plotly_js}" charset="utf-8"></script>
<style>
  :root {{ --texto:{TEXTO}; --texto-2:{TEXTO_SECUNDARIO}; --borda:#e6e6e6; --fundo:#f6f7f9; --azul:{AZUL}; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Inter, "Segoe UI", system-ui, sans-serif; color:var(--texto); background:var(--fundo); }}
  header {{ background:#fff; border-bottom:1px solid var(--borda); }}
  .conteudo {{ max-width:1180px; margin:0 auto; padding:20px; }}
  header .conteudo {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:end; gap:8px; }}
  h1 {{ font-size:22px; margin:0; }} h2 {{ font-size:16px; margin:0 0 12px; }}
  .sub {{ color:var(--texto-2); font-size:14px; margin-top:4px; }}
  .aviso {{ font-size:13px; color:#7a5a00; background:#fff7e0; border:1px solid #f3dc9b; padding:6px 10px; border-radius:6px; }}
  .cartoes {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; margin-bottom:16px; }}
  .cartao, .bloco {{ min-width:0; background:#fff; border:1px solid var(--borda); border-radius:10px; padding:16px; }}
  .cartao {{ display:flex; flex-direction:column; gap:4px; }}
  .cartao .rotulo, .cartao .detalhe {{ color:var(--texto-2); font-size:13px; }}
  .cartao strong {{ font-size:24px; font-variant-numeric:tabular-nums; }}
  .grade {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; margin-bottom:16px; }}
  .largo {{ grid-column:1 / -1; }}
  .nota {{ color:var(--texto-2); font-size:13px; margin:-6px 0 10px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--borda); }}
  th {{ color:var(--texto-2); font-weight:600; font-size:13px; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  details {{ margin-top:10px; }} summary {{ cursor:pointer; color:var(--azul); font-size:14px; }}
  ul {{ margin:6px 0 0; padding-left:18px; }} li {{ margin:3px 0; }}
  footer {{ color:var(--texto-2); font-size:13px; text-align:center; padding:8px 20px 28px; }}
  @media (max-width: 760px) {{ .grade {{ grid-template-columns:minmax(0,1fr); }} .conteudo {{ padding:14px; }} .cartao strong {{ font-size:21px; }} }}
</style>
</head>
<body>
<header><div class="conteudo">
  <div><h1>Painel de vendas · {escape(empresa)}</h1>
  <div class="sub">Período: {inicio} a {fim} · gerado em {datetime.now():%d/%m/%Y %H:%M}</div></div>
  <span class="aviso">Projeto de demonstração: empresa e dados fictícios</span>
</div></header>
<main class="conteudo">
  <section class="cartoes">{cartoes}</section>
  <section class="grade">
    <div class="bloco largo"><h2>Faturamento por mês</h2>
      {_div(grafico_mensal(ind), "Gráfico de barras do faturamento mensal")}
      <details><summary>Ver em tabela</summary>{mensal}</details></div>
    <div class="bloco"><h2>Faturamento por categoria</h2>{_div(grafico_categorias(ind), "Faturamento por categoria de produto")}</div>
    <div class="bloco"><h2>Faturamento por estado</h2>{_div(grafico_ufs(ind), "Faturamento por estado")}</div>
    <div class="bloco largo"><h2>Curva ABC de produtos</h2>
      <p class="nota">Classe A: produtos que somam 80% do faturamento. Classe B: os próximos 15%. Classe C: o restante.</p>
      {_div(grafico_abc(ind), "Faturamento por produto, colorido pela classe da curva ABC")}</div>
    <div class="bloco largo"><h2>Desempenho por vendedor</h2>{vendedores}</div>
    <div class="bloco largo"><h2>Qualidade da planilha</h2>
      <p class="nota">{numero(res.linhas_lidas)} linhas lidas, {numero(len(res.vendas))} usadas no painel.</p>
      <div class="grade" style="margin:0">
        <div><strong>Corrigido automaticamente</strong><ul>{correcoes or "<li>nada a corrigir</li>"}</ul></div>
        <div><strong>Descartado</strong> (lista completa na planilha-resumo)<ul>{descartes or "<li>nenhuma linha</li>"}</ul></div>
      </div></div>
  </section>
</main>
<footer>Gerado com Python (pandas + Plotly) a partir de uma planilha Excel.</footer>
</body>
</html>"""
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(html, encoding="utf-8")
    return destino
