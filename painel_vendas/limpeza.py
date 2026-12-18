"""Leitura e limpeza da planilha de vendas."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import pandas as pd

COLUNAS = {
    "Data": "data", "Pedido": "pedido", "Cliente": "cliente", "Vendedor": "vendedor",
    "UF": "uf", "Categoria": "categoria", "Produto": "produto", "Quantidade": "quantidade",
    "Preço unitário": "preco_unitario", "Desconto": "desconto", "Status": "status",
}
STATUS_VALIDOS = {"faturado", "cancelado", "devolvido"}


@dataclass
class Resultado:
    """Dados limpos e o registro do que foi corrigido ou descartado."""

    vendas: pd.DataFrame
    linhas_lidas: int
    correcoes: dict[str, int] = field(default_factory=dict)
    descartes: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def total_corrigido(self) -> int:
        return sum(self.correcoes.values())


def converter_moeda(valor) -> float | None:
    """Converte 1234.5, "1234,50" ou "R$ 1.234,50" em float. Vazio vira None."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = re.sub(r"[^\d,.\-]", "", str(valor))
    if not texto:
        return None
    if "," in texto:  # formato brasileiro: ponto separa milhar, vírgula separa decimal
        texto = texto.replace(".", "").replace(",", ".")
    return float(texto)


def converter_data(valor) -> date | None:
    """Aceita datas do Excel ou texto no formato dd/mm/aaaa."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def normalizar_nome(valor) -> str:
    """Remove espaços sobrando e padroniza maiúsculas: "  ANA  RIBEIRO " -> "Ana Ribeiro"."""
    texto = " ".join(str(valor).split())
    return " ".join(p if p.lower() in {"de", "da", "do", "dos", "das", "e"} else p.capitalize()
                    for p in texto.lower().split())


def limpar(bruto: pd.DataFrame) -> Resultado:
    faltando = set(COLUNAS) - set(bruto.columns)
    if faltando:
        raise ValueError(f"A planilha não tem as colunas: {', '.join(sorted(faltando))}")

    df = bruto.rename(columns=COLUNAS)[list(COLUNAS.values())].copy()
    df.insert(0, "linha_planilha", range(2, len(df) + 2))  # linha 1 é o cabeçalho
    correcoes: dict[str, int] = {}
    descartes: list[pd.DataFrame] = []

    def registrar(nome: str, mascara: pd.Series) -> None:
        quantidade = int(mascara.sum())
        if quantidade:
            correcoes[nome] = correcoes.get(nome, 0) + quantidade

    def contar(nome: str, antes: pd.Series, depois: pd.Series) -> None:
        registrar(nome, antes.astype(str) != depois.astype(str))

    def descartar(mascara: pd.Series, motivo: str) -> None:
        nonlocal df
        if mascara.any():
            descartes.append(df.loc[mascara, ["linha_planilha", "pedido", "produto"]].assign(motivo=motivo))
            df = df.loc[~mascara]

    def eram_texto(coluna: str) -> pd.Series:
        return df[coluna].map(lambda v: isinstance(v, str))

    datas = df["data"].map(converter_data)
    registrar("Datas escritas como texto", eram_texto("data") & datas.notna())
    df["data"] = datas

    precos = df["preco_unitario"].map(converter_moeda)
    registrar("Preços com R$ ou vírgula", eram_texto("preco_unitario") & precos.notna())
    df["preco_unitario"] = precos

    for coluna in ("vendedor", "cliente"):
        novo = df[coluna].map(normalizar_nome)
        contar("Nomes com espaços ou maiúsculas fora do padrão", df[coluna], novo)
        df[coluna] = novo

    uf = df["uf"].astype(str).str.strip().str.upper()
    contar("UF em minúsculas ou com espaços", df["uf"], uf)
    df["uf"] = uf

    df["status"] = df["status"].astype(str).str.strip().str.lower()
    df["desconto"] = pd.to_numeric(df["desconto"], errors="coerce").fillna(0.0)
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")

    descartar(df["data"].isna(), "Data inválida")
    descartar(df["quantidade"].isna() | (df["quantidade"] <= 0), "Quantidade vazia ou zero")
    descartar(df["preco_unitario"].isna() | (df["preco_unitario"] <= 0), "Preço vazio ou zero")
    descartar(~df["status"].isin(STATUS_VALIDOS), "Status desconhecido")
    descartar(df.duplicated(subset=[c for c in df.columns if c != "linha_planilha"], keep="first"), "Linha duplicada")

    df["quantidade"] = df["quantidade"].astype(int)
    df["data"] = pd.to_datetime(df["data"])
    df["valor_bruto"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    df["valor_liquido"] = (df["valor_bruto"] * (1 - df["desconto"])).round(2)

    return Resultado(
        vendas=df.reset_index(drop=True),
        linhas_lidas=len(bruto),
        correcoes=correcoes,
        descartes=pd.concat(descartes, ignore_index=True) if descartes else pd.DataFrame(columns=["linha_planilha", "pedido", "produto", "motivo"]),
    )


def carregar(caminho: str | Path) -> Resultado:
    bruto = pd.read_excel(caminho, sheet_name=0, dtype=object)
    return limpar(bruto)
