"""Gera o dashboard interativo (um único arquivo HTML) com Plotly."""

from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path

import plotly.graph_objects as go
from plotly.offline import get_plotlyjs_version

from .destaques import (resumo_mensal, seta_svg, sparkline_svg, titulo_abc, titulo_categorias, titulo_ufs, variacao)
from .formatos import moeda, numero, percentual
from .indicadores import Indicadores
from .limpeza import Resultado

AZUL = "#0f4fa8"          # destaque (pico, líder, classe A)
AZUL_SUAVE = "#8db8ee"    # demais barras
# Curva ABC: um só tom de azul, em três intensidades
CLASSES_ABC = {"A": "#0f4fa8", "B": "#4d8fe0", "C": "#a9cdf5"}
ACUMULADO = "#d9480f"     # linha do % acumulado: visível sobre o azul e sobre o branco
FONTE = "Archivo, Segoe UI, system-ui, sans-serif"
TEXTO = "#191919"
TEXTO_SECUNDARIO = "#666666"
GRADE = "#ececec"


def _layout(fig: go.Figure, altura: int = 320, **extra) -> go.Figure:
    fig.update_layout(
        height=altura,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONTE, size=13, color=TEXTO_SECUNDARIO),
        separators=",.",
        bargap=0.25,
        hoverlabel=dict(bgcolor="white", bordercolor=GRADE, font=dict(color=TEXTO, size=13)),
        **({"showlegend": False} | extra),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRADE, ticks="", automargin=True)
    fig.update_yaxes(gridcolor=GRADE, zeroline=False, automargin=True)
    return fig


def _cores(n: int, destaque: int) -> list[str]:
    return [AZUL if i == destaque else AZUL_SUAVE for i in range(n)]


def grafico_mensal(ind: Indicadores) -> go.Figure:
    m = ind.mensal
    resumo = resumo_mensal(m)
    pos = resumo["posicao_pico"]
    fig = go.Figure(go.Bar(
        x=m["rotulo"], y=m["faturamento"], marker=dict(color=_cores(len(m), pos), cornerradius=4),
        text=[moeda(v, 0) if i == pos else "" for i, v in enumerate(m["faturamento"])],
        textposition="outside", cliponaxis=False, constraintext="none", textangle=0, textfont=dict(color=TEXTO, size=13),
        customdata=list(zip(m["pedidos"], m["ticket_medio"], m["variacao"].fillna(0))),
        hovertemplate="<b>%{x}</b><br>Faturamento: R$ %{y:,.2f}<br>Pedidos: %{customdata[0]}"
                      "<br>Ticket médio: R$ %{customdata[1]:,.2f}<br>Variação: %{customdata[2]:+.1%}<extra></extra>",
    ))
    if len(m) > 1:
        fig.add_hline(
            y=resumo["media"], line=dict(color=TEXTO, width=1.5, dash="dash"),
            annotation_text=f"média {moeda(resumo['media'], 0)}", annotation_position="top left", annotation_xshift=6,
            annotation_font=dict(color=TEXTO, size=12), annotation_bgcolor="rgba(255,255,255,.85)",
        )
    maximo = float(m["faturamento"].max())
    return _layout(fig, yaxis=dict(tickprefix="R$ ", tickformat="~s", range=[0, maximo * 1.15]))


def grafico_categorias(ind: Indicadores) -> go.Figure:
    c = ind.categorias.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=c["faturamento"], y=c["categoria"], orientation="h",
        marker=dict(color=_cores(len(c), len(c) - 1), cornerradius=4),
        text=[percentual(p, 0) for p in c["participacao"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=TEXTO),
        hovertemplate="<b>%{y}</b><br>R$ %{x:,.2f}<extra></extra>",
    ))
    _layout(fig, altura=280, xaxis=dict(tickprefix="R$ ", tickformat="~s", showgrid=True, gridcolor=GRADE),
            yaxis=dict(showgrid=False, ticksuffix="  "))
    return fig.update_layout(margin=dict(r=44))


def grafico_abc(ind: Indicadores) -> go.Figure:
    """Barras por produto (um azul em três tons) e a linha do % acumulado no eixo secundário (topo)."""
    fig = go.Figure()
    original = ind.produtos
    acumulado = original["participacao"].cumsum()
    p = original.iloc[::-1]
    for classe, cor in CLASSES_ABC.items():
        parte = p[p["classe_abc"] == classe]
        if parte.empty:
            continue
        fig.add_bar(
            x=parte["faturamento"], y=parte["produto"], orientation="h", name=f"Classe {classe}",
            marker=dict(color=cor, cornerradius=4), customdata=parte[["categoria", "participacao"]],
            hovertemplate="<b>%{y}</b><br>%{customdata[0]}<br>R$ %{x:,.2f} (%{customdata[1]:.1%})"
                          f"<br>Classe {classe}<extra></extra>",
        )
    fig.add_trace(go.Scatter(
        x=acumulado.iloc[::-1], y=p["produto"], xaxis="x2", mode="lines+markers", name="% acumulado",
        line=dict(color=ACUMULADO, width=2.5), marker=dict(size=6, color=ACUMULADO, line=dict(color="white", width=1)),
        hovertemplate="<b>%{y}</b><br>Acumulado: %{x:.1%}<extra></extra>",
    ))
    return _layout(
        fig, altura=600, showlegend=True,
        legend=dict(orientation="h", x=0, y=-0.07, yanchor="top", font=dict(color=TEXTO)),
        xaxis=dict(tickprefix="R$ ", tickformat="~s", showgrid=True, gridcolor=GRADE),
        xaxis2=dict(overlaying="x", side="top", range=[0, 1.02], tickformat=".0%", showgrid=False,
                    title=dict(text="% acumulado", font=dict(size=12)), tickvals=[0, .5, .8, 1], tickangle=0),
        yaxis=dict(showgrid=False, ticksuffix="  ", categoryorder="array", categoryarray=list(p["produto"])),
    )


def grafico_ufs(ind: Indicadores) -> go.Figure:
    u = ind.ufs
    fig = go.Figure(go.Bar(
        x=u["uf"], y=u["faturamento"], marker=dict(color=_cores(len(u), 0), cornerradius=4),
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
    """Tabela que, no celular, vira uma lista de cartões (cada célula traz seu rótulo em data-label)."""
    th = "".join(f'<th scope="col" class="{"num" if i in numericas else ""}">{escape(c)}</th>' for i, c in enumerate(cabecalho))
    trs = "".join(
        "<tr>" + "".join(
            f'<td data-label="{escape(cabecalho[i])}" class="{"num" if i in numericas else "chave"}">{escape(v)}</td>'
            for i, v in enumerate(l)
        ) + "</tr>"
        for l in linhas
    )
    return f'<table class="empilha"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>'


def gerar(ind: Indicadores, res: Resultado, destino: Path, empresa: str = "Distribuidora Exemplo") -> Path:
    inicio = res.vendas["data"].min().strftime("%d/%m/%Y")
    fim = res.vendas["data"].max().strftime("%d/%m/%Y")
    ultimo = ind.mensal.iloc[-1]

    var = variacao(ind.crescimento_ultimo_mes)
    spark = sparkline_svg(
        [float(v) for v in ind.mensal["faturamento"]],
        f"Faturamento mensal, de {moeda(float(ind.mensal['faturamento'].iloc[0]), 0)} em {ind.mensal['rotulo'].iloc[0]} "
        f"a {moeda(float(ultimo['faturamento']), 0)} em {ultimo['rotulo']}",
    )
    bloco_spark = (
        f'<div class="spark-bloco">{spark}<span class="spark-legenda">'
        f'{escape(ind.mensal["rotulo"].iloc[0])} a {escape(ultimo["rotulo"])}</span></div>'
    ) if spark else ""
    destaque = (
        '<div class="cartao principal"><span class="rotulo">Faturamento</span>'
        f'<strong>{escape(moeda(ind.faturamento, 0))}</strong>'
        f'<span class="detalhe">pedidos faturados, já com desconto</span>{bloco_spark}</div>'
    )
    chip = (f'<span class="variacao {var["direcao"]}" title="{escape(var["leitura"])}">{seta_svg(var["direcao"])}'
            f'<b>{escape(var["texto"])}</b><span class="sr">{escape(var["leitura"])}</span></span>')
    comparacao = "em relação ao mês anterior" if var["direcao"] != "nenhuma" else "sem mês anterior para comparar"
    cartoes = destaque + "".join([
        _cartao("Pedidos faturados", numero(ind.pedidos), f"{numero(ind.itens_vendidos)} itens vendidos"),
        _cartao("Ticket médio", moeda(ind.ticket_medio), "faturamento ÷ pedidos"),
        f'<div class="cartao"><span class="rotulo">Último mês ({escape(ultimo["rotulo"])})</span>'
        f'<strong>{escape(moeda(float(ultimo["faturamento"]), 0))}</strong>{chip}'
        f'<span class="detalhe">{comparacao}</span></div>',
        _cartao("Cancelados ou devolvidos", percentual(ind.taxa_cancelamento), "dos pedidos do período"),
    ])
    resumo = resumo_mensal(ind.mensal)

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
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;700&display=swap" rel="stylesheet">
<script src="{plotly_js}" charset="utf-8"></script>
<style>
  :root {{ --texto:{TEXTO}; --texto-2:{TEXTO_SECUNDARIO}; --borda:#e1e4e8; --fundo:#f3f5f8; --azul:{AZUL}; --alta:#0a6b3f; --queda:#b3261e; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:{FONTE}; color:var(--texto); background:var(--fundo); }}
  .sr {{ position:absolute; left:-9999px; }}
  header {{ background:#0c2a52; color:#fff; }}
  .conteudo {{ max-width:1180px; margin:0 auto; padding:20px; }}
  header .conteudo {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:end; gap:8px; padding-top:24px; padding-bottom:24px; }}
  h1 {{ font-size:24px; margin:0; letter-spacing:-.01em; }} h2 {{ font-size:18px; line-height:1.3; margin:0 0 12px; }}
  h2 small {{ display:block; font-size:13px; font-weight:400; color:var(--texto-2); margin-top:2px; }}
  .sub {{ color:#c4d3ea; font-size:14px; margin-top:4px; }}
  .aviso {{ font-size:13px; color:#3d2e00; background:#ffe9a8; padding:6px 10px; border-radius:6px; }}
  .cartoes {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-bottom:16px; }}
  .cartao, .bloco {{ min-width:0; background:#fff; border:1px solid var(--borda); border-radius:10px; padding:16px; }}
  .cartao {{ display:flex; flex-direction:column; gap:4px; }}
  .cartao .rotulo, .cartao .detalhe {{ color:var(--texto-2); font-size:13px; }}
  .cartao strong {{ font-size:24px; font-variant-numeric:tabular-nums; }}
  .cartao.principal {{ grid-column:span 2; grid-row:span 2; background:#0c2a52; border-color:#0c2a52; color:#fff; justify-content:center; padding:22px; }}
  .cartao.principal .rotulo, .cartao.principal .detalhe {{ color:#c4d3ea; }}
  .cartao.principal strong {{ font-size:clamp(34px,5vw,50px); line-height:1.05; letter-spacing:-.02em; }}
  .spark-bloco {{ margin-top:14px; }}
  .spark {{ width:100%; height:auto; display:block; }}
  .spark-area {{ fill:rgba(141,184,238,.22); }} .spark-linha {{ stroke:#8db8ee; stroke-width:2.5; }} .spark-ponto {{ fill:#fff; }}
  .spark-legenda {{ font-size:12px; color:#c4d3ea; }}
  .variacao {{ display:inline-flex; align-items:center; gap:6px; align-self:flex-start; font-size:15px; padding:2px 10px; border-radius:999px; background:#eceff3; }}
  .variacao.alta {{ color:var(--alta); background:#dff3e8; }} .variacao.queda {{ color:var(--queda); background:#fbe4e1; }}
  .grade {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; margin-bottom:16px; }}
  .largo {{ grid-column:1 / -1; }}
  .nota {{ color:var(--texto-2); font-size:13px; margin:-6px 0 10px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--borda); }}
  th {{ color:var(--texto-2); font-weight:600; font-size:13px; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  details {{ margin-top:10px; }} summary {{ cursor:pointer; color:var(--azul); font-size:14px; min-height:32px; }}
  :focus-visible {{ outline:3px solid #0b57d0; outline-offset:2px; }}
  ul {{ margin:6px 0 0; padding-left:18px; }} li {{ margin:3px 0; }}
  footer {{ color:var(--texto-2); font-size:13px; text-align:center; padding:8px 20px 28px; }}
  @media (max-width: 760px) {{
    .grade {{ grid-template-columns:minmax(0,1fr); }} .conteudo {{ padding:14px; }}
    .cartoes {{ grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }}
    .cartao.principal {{ grid-column:1 / -1; grid-row:auto; padding:18px; }}
    .cartao {{ padding:12px; }} .cartao strong {{ font-size:19px; }}
    .cartao.principal strong {{ font-size:36px; }}
    table.empilha thead {{ position:absolute; left:-9999px; }}
    table.empilha, table.empilha tbody, table.empilha tr, table.empilha td {{ display:block; width:100%; }}
    table.empilha tr {{ border:1px solid var(--borda); border-radius:8px; padding:6px 10px; margin-bottom:10px; }}
    table.empilha td {{ display:flex; justify-content:space-between; gap:12px; text-align:right; border:0; padding:5px 0; }}
    table.empilha td::before {{ content:attr(data-label); color:var(--texto-2); font-size:13px; text-align:left; }}
    table.empilha td.chave {{ font-weight:700; font-size:15px; text-align:left; border-bottom:1px solid var(--borda); padding-bottom:7px; margin-bottom:3px; }}
    table.empilha td.chave::before {{ content:none; }}
  }}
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
    <div class="bloco largo"><h2>{escape(resumo["titulo"])}<small>Faturamento por mês</small></h2>
      {_div(grafico_mensal(ind), "Gráfico de barras do faturamento mensal")}
      <details><summary>Ver em tabela</summary>{mensal}</details></div>
    <div class="bloco"><h2>{escape(titulo_categorias(ind.categorias))}<small>Faturamento por categoria</small></h2>{_div(grafico_categorias(ind), "Faturamento por categoria de produto")}</div>
    <div class="bloco"><h2>{escape(titulo_ufs(ind.ufs))}<small>Faturamento por estado</small></h2>{_div(grafico_ufs(ind), "Faturamento por estado")}</div>
    <div class="bloco largo"><h2>{escape(titulo_abc(ind.produtos))}<small>Curva ABC de produtos</small></h2>
      <p class="nota">Barras: faturamento de cada produto, em três tons da mesma cor. Classe A: produtos que somam 80% do faturamento; B: os próximos 15%; C: o restante. A linha laranja mostra o % acumulado (eixo no topo).</p>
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
