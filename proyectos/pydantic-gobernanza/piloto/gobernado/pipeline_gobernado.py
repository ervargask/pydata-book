"""Pipeline GOBERNADO de MercaDemo Sur: el legado envuelto, sin modificarlo.

Integración: UNA línea por etapa. La orquestación replica legado.ejecutar().
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from gobernanza.gate import gobernado
from legado import pipeline_legado as legado

cargar_clientes = gobernado("ingesta")(legado.cargar_clientes)
preparar_clientes = gobernado("preparacion")(legado.preparar_clientes)
exportar_marketing = gobernado("exportacion", finalidad="marketing")(legado.exportar_marketing)
exportar_analitica = gobernado("exportacion", finalidad="analitica")(legado.exportar_analitica)


def ejecutar(ruta: str | Path) -> dict[str, pd.DataFrame]:
    df = preparar_clientes(cargar_clientes(ruta))
    return {"marketing": exportar_marketing(df), "analitica": exportar_analitica(df)}
