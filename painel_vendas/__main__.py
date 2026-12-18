"""Uso: python -m painel_vendas dados/vendas.xlsx [--html docs/index.html] [--excel saida/resumo.xlsx]"""

from __future__ import annotations

import argparse
from pathlib import Path

from . import planilha, relatorio_html
from .formatos import moeda, numero
from .indicadores import calcular
from .limpeza import carregar


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="painel_vendas", description="Gera o painel de vendas a partir de uma planilha Excel.")
    parser.add_argument("planilha", type=Path, help="arquivo .xlsx com as vendas")
    parser.add_argument("--html", type=Path, default=Path("docs/index.html"), help="onde salvar o dashboard")
    parser.add_argument("--excel", type=Path, default=Path("saida/resumo.xlsx"), help="onde salvar a planilha-resumo")
    parser.add_argument("--empresa", default="Distribuidora Exemplo", help="nome exibido no painel")
    args = parser.parse_args(argumentos)

    if not args.planilha.exists():
        parser.error(f"arquivo não encontrado: {args.planilha}")

    resultado = carregar(args.planilha)
    indicadores = calcular(resultado.vendas)
    relatorio_html.gerar(indicadores, resultado, args.html, args.empresa)
    planilha.gerar(indicadores, resultado, args.excel)

    print(f"{numero(resultado.linhas_lidas)} linhas lidas · {numero(resultado.total_corrigido)} valores corrigidos · "
          f"{numero(len(resultado.descartes))} linhas descartadas")
    print(f"Faturamento: {moeda(indicadores.faturamento)} em {numero(indicadores.pedidos)} pedidos")
    print(f"Dashboard: {args.html}")
    print(f"Planilha-resumo: {args.excel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
