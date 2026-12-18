"""Formatação de números no padrão brasileiro."""

from __future__ import annotations


def moeda(valor: float, casas: int = 2) -> str:
    texto = f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def numero(valor: float) -> str:
    return f"{valor:,.0f}".replace(",", ".")


def percentual(valor: float | None, casas: int = 1, sinal: bool = False) -> str:
    if valor is None:
        return "—"
    texto = f"{valor * 100:{'+' if sinal else ''}.{casas}f}".replace(".", ",")
    return f"{texto}%"
