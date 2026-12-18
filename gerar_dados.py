"""Gera a planilha de exemplo dados/vendas.xlsx com vendas FICTÍCIAS.

De propósito, a planilha vem "suja" como as que chegam de clientes reais:
datas em texto, valores como "R$ 1.234,56", nomes com espaços e maiúsculas
misturadas, linhas duplicadas e linhas sem quantidade.

Uso: python gerar_dados.py
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEMENTE = 2026

PRODUTOS = {
    "Cimento": [("Cimento CP-II 50kg", 38.90), ("Argamassa AC-I 20kg", 17.50), ("Rejunte 1kg", 9.90)],
    "Elétrica": [("Cabo flexível 2,5mm 100m", 289.00), ("Disjuntor 20A", 24.90), ("Tomada 10A", 12.50), ("Lâmpada LED 9W", 8.90)],
    "Hidráulica": [("Tubo PVC 25mm 6m", 21.90), ("Registro de gaveta 3/4", 54.00), ("Caixa d'água 500L", 389.00)],
    "Pintura": [("Tinta acrílica 18L", 329.00), ("Massa corrida 25kg", 79.90), ("Rolo de lã 23cm", 29.90)],
    "Ferramentas": [("Furadeira de impacto 650W", 249.00), ("Trena 5m", 22.90), ("Jogo de chaves 12 peças", 89.90)],
}
CATALOGO = [(categoria, item) for categoria, itens in PRODUTOS.items() for item in itens]
VENDEDORES = ["Ana Ribeiro", "Bruno Teixeira", "Carla Mendes", "Diego Farias", "Elisa Prado"]
UFS = {"MG": 0.40, "RJ": 0.22, "SP": 0.20, "ES": 0.10, "BA": 0.08}
CLIENTES = [f"Cliente {n:03d}" for n in range(1, 181)]


def _sazonalidade(dia: date) -> float:
    # Mais vendas no segundo semestre (obras antes das chuvas) e menos no domingo.
    base = 0.8 + 0.4 * (dia.month / 12)
    return 0.0 if dia.weekday() == 6 else base


def gerar(caminho: Path = Path("dados/vendas.xlsx")) -> Path:
    aleatorio = random.Random(SEMENTE)
    linhas: list[dict] = []
    pedido = 10000
    dia = date(2026, 1, 2)
    while dia <= date(2026, 11, 30):
        for _ in range(round(aleatorio.gauss(7, 2) * _sazonalidade(dia))):
            pedido += 1
            cliente = aleatorio.choice(CLIENTES)
            vendedor = aleatorio.choice(VENDEDORES)
            uf = aleatorio.choices(list(UFS), weights=list(UFS.values()))[0]
            status = aleatorio.choices(["Faturado", "Cancelado", "Devolvido"], weights=[90, 7, 3])[0]
            desconto = aleatorio.choice([0, 0, 0, 0.05, 0.10])
            for categoria, (produto, preco) in aleatorio.sample(CATALOGO, k=aleatorio.randint(1, 4)):
                linhas.append({
                    "Data": dia, "Pedido": pedido, "Cliente": cliente, "Vendedor": vendedor,
                    "UF": uf, "Categoria": categoria, "Produto": produto,
                    "Quantidade": aleatorio.randint(1, 20), "Preço unitário": preco,
                    "Desconto": desconto, "Status": status,
                })
        dia += timedelta(days=1)

    # "Sujeira" típica de planilhas preenchidas à mão.
    for linha in aleatorio.sample(linhas, k=len(linhas) // 12):
        linha["Data"] = linha["Data"].strftime("%d/%m/%Y")
    for linha in aleatorio.sample(linhas, k=len(linhas) // 15):
        linha["Preço unitário"] = "R$ " + f"{linha['Preço unitário']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    for linha in aleatorio.sample(linhas, k=len(linhas) // 20):
        linha["Vendedor"] = "  " + linha["Vendedor"].upper() + " "
    for linha in aleatorio.sample(linhas, k=len(linhas) // 25):
        linha["UF"] = linha["UF"].lower() + " "
    for linha in aleatorio.sample(linhas, k=12):
        linha["Quantidade"] = None
    duplicadas = [dict(linha) for linha in aleatorio.sample(linhas, k=25)]
    linhas.extend(duplicadas)
    aleatorio.shuffle(linhas)

    caminho.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(linhas).to_excel(caminho, index=False, sheet_name="Vendas")
    return caminho


if __name__ == "__main__":
    destino = gerar()
    print(f"Planilha de exemplo criada em {destino}")
