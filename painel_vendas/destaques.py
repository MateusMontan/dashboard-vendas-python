"""Textos e elementos que dizem algo sobre os dados: títulos de achado, variação e sparkline.

Tudo é calculado a partir dos indicadores, então continua correto para qualquer planilha
(inclusive com um único mês).
"""

from __future__ import annotations

from html import escape

import pandas as pd

from .formatos import moeda, percentual

MESES_COMPLETOS = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]


def nome_mes(periodo: pd.Period) -> str:
    """Ex.: julho de 2026."""
    return f"{MESES_COMPLETOS[periodo.month - 1]} de {periodo.year}"


def _primeira_maiuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def resumo_mensal(mensal: pd.DataFrame) -> dict:
    """Mês de pico, média mensal e o título que resume o gráfico mensal."""
    media = float(mensal["faturamento"].mean())
    pos = int(mensal["faturamento"].to_numpy().argmax())
    pico = mensal.iloc[pos]
    valor = float(pico["faturamento"])
    if len(mensal) == 1:
        titulo = f"{_primeira_maiuscula(nome_mes(pico['mes']))} faturou {moeda(valor, 0)} (único mês da planilha)"
    elif valor <= media * 1.005:
        titulo = f"O faturamento ficou estável, em média {moeda(media, 0)} por mês"
    else:
        acima = valor / media - 1
        titulo = (f"{_primeira_maiuscula(nome_mes(pico['mes']))} foi o melhor mês: {moeda(valor, 0)}, "
                  f"{percentual(acima, 0)} acima da média mensal")
    return {"posicao_pico": pos, "valor_pico": valor, "media": media, "titulo": titulo}


def titulo_categorias(categorias: pd.DataFrame) -> str:
    topo = categorias.iloc[0]
    if len(categorias) == 1:
        return f"Todo o faturamento vem de {topo['categoria']}"
    return f"{topo['categoria']} lidera, com {percentual(float(topo['participacao']), 0)} do faturamento"


def titulo_ufs(ufs: pd.DataFrame) -> str:
    total = float(ufs["faturamento"].sum())
    topo = ufs.iloc[0]
    if len(ufs) == 1:
        return f"Todo o faturamento vem de {topo['uf']}"
    return f"{topo['uf']} concentra {percentual(float(topo['faturamento']) / total, 0)} do faturamento"


def titulo_abc(produtos: pd.DataFrame) -> str:
    """Quantos produtos formam a classe A e quanto do faturamento eles respondem."""
    total = len(produtos)
    classe_a = produtos[produtos["classe_abc"] == "A"]
    qtd = len(classe_a)
    parcela = float(classe_a["participacao"].sum())
    if total == 1:
        return "O único produto responde por 100% do faturamento"
    return (f"{qtd} de {total} produtos ({percentual(qtd / total, 0)}) "
            f"respondem por {percentual(parcela, 0)} do faturamento")


def variacao(valor: float | None) -> dict:
    """Direção, texto com sinal e rótulo acessível da variação mensal."""
    if valor is None or pd.isna(valor):
        return {"direcao": "nenhuma", "texto": "—", "leitura": "sem mês anterior para comparar"}
    texto = percentual(valor, 1, sinal=True)
    if round(valor * 100, 1) == 0:
        return {"direcao": "estavel", "texto": percentual(0.0, 1), "leitura": "estável em relação ao mês anterior"}
    direcao = "alta" if valor > 0 else "queda"
    leitura = f"{'alta' if valor > 0 else 'queda'} de {percentual(abs(valor), 1)} em relação ao mês anterior"
    return {"direcao": direcao, "texto": texto, "leitura": leitura}


def seta_svg(direcao: str) -> str:
    """Triângulo para cima (alta), para baixo (queda) ou traço (estável)."""
    formas = {
        "alta": '<path d="M7 2 13 11H1z"/>',
        "queda": '<path d="M7 12 1 3h12z"/>',
        "estavel": '<rect x="1" y="6" width="12" height="2" rx="1"/>',
        "nenhuma": '<rect x="3" y="6" width="8" height="2" rx="1"/>',
    }
    return f'<svg viewBox="0 0 14 14" width="14" height="14" fill="currentColor" aria-hidden="true">{formas[direcao]}</svg>'


def sparkline_svg(valores: list[float], rotulo: str, largura: int = 600, altura: int = 64) -> str:
    """Mini gráfico de linha. Com menos de 2 pontos não há tendência a mostrar."""
    if len(valores) < 2:
        return ""
    menor, maior = min(valores), max(valores)
    amplitude = (maior - menor) or 1.0
    pad = 5
    passo = (largura - 2 * pad) / (len(valores) - 1)
    pontos = [(pad + i * passo, pad + (altura - 2 * pad) * (1 - (v - menor) / amplitude)) for i, v in enumerate(valores)]
    linha = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
    area = f"{pontos[0][0]:.1f},{altura} {linha} {pontos[-1][0]:.1f},{altura}"
    ux, uy = pontos[-1]
    return (
        f'<svg class="spark" viewBox="0 0 {largura} {altura}" role="img" '
        f'aria-label="{escape(rotulo)}"><polygon points="{area}" class="spark-area"/>'
        f'<polyline points="{linha}" class="spark-linha" fill="none" vector-effect="non-scaling-stroke"/>'
        f'<circle cx="{ux:.1f}" cy="{uy:.1f}" r="4.5" class="spark-ponto"/></svg>'
    )
