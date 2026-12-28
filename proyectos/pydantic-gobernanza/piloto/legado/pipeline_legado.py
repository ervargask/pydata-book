"""Pipeline LEGADO de MercaDemo Sur (ficticia). No se modifica en el piloto.

Etapas: cargar → preparar → exportar (marketing / analítica).
Contiene a propósito los problemas descritos en empresa.md.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def cargar_clientes(ruta: str | Path) -> pd.DataFrame:
    return pd.read_csv(ruta)


def preparar_clientes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["email"] = df["email"].str.strip().str.lower()
    df["pais"] = df["pais"].str.strip().str.upper()
    df["segmento"] = pd.cut(df["compras_12m"], bins=[-1, 4, 12, 10_000], labels=["bajo", "medio", "alto"]).astype(str)
    return df


def exportar_marketing(df: pd.DataFrame) -> pd.DataFrame:
    # Problema 1 y 3: no filtra consentimiento y envía nombre y teléfono.
    return df[["cliente_id", "nombre", "email", "telefono", "comuna", "pais", "segmento"]].reset_index(drop=True)


def exportar_analitica(df: pd.DataFrame) -> pd.DataFrame:
    # Problema 2: incluye el RUT.
    return df[["cliente_id", "rut", "edad", "comuna", "compras_12m", "segmento"]].reset_index(drop=True)


def ejecutar(ruta: str | Path) -> dict[str, pd.DataFrame]:
    df = preparar_clientes(cargar_clientes(ruta))
    return {"marketing": exportar_marketing(df), "analitica": exportar_analitica(df)}
