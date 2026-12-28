"""Gate no invasivo: gobierna un pipeline legado sin reescribirlo.

Uso (una línea por etapa, el código legado no se toca):

    cargar = gobernado("ingesta")(legado.cargar_clientes)
    exportar = gobernado("exportacion", finalidad="marketing")(legado.exportar_marketing)

Modos:
- "observar": la salida es idéntica a la del legado; solo se registra lo que se habría
  bloqueado. Sirve para medir el impacto antes de activar.
- "bloquear": se descartan los registros no elegibles (cuarentena) y, si hay finalidad,
  la salida se proyecta al contrato (minimización + tratamientos).

La política se lee del Registro en CADA llamada: aprobar una nueva versión cambia el
comportamiento sin tocar código. Sin política aprobada el gate falla cerrado.
"""
from __future__ import annotations

import functools
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Literal

import duckdb
import pandas as pd

from .contrato import evaluar_registro, version_contrato
from .pipeline import aplicar_tratamientos, seudonimizar
from .registro import Registro

Modo = Literal["observar", "bloquear"]

_DDL = [
    """CREATE TABLE IF NOT EXISTS ejecuciones(run_id VARCHAR, etapa VARCHAR, finalidad VARCHAR, modo VARCHAR,
       version_politica VARCHAR, huella_politica VARCHAR, version_contrato VARCHAR, filas_entrada INTEGER,
       filas_salida INTEGER, filas_con_hallazgos INTEGER, columnas_no_declaradas VARCHAR,
       columnas_eliminadas VARCHAR, ts_utc VARCHAR)""",
    # Solo seudónimo + regla: la evidencia no conserva datos personales.
    "CREATE TABLE IF NOT EXISTS decisiones(run_id VARCHAR, etapa VARCHAR, finalidad VARCHAR, sujeto VARCHAR, accion VARCHAR, motivo VARCHAR)",
]


@dataclass
class ConfigGobernanza:
    registro: Registro
    ruta_db: str
    modo: Modo = "observar"
    clave: str = "cliente_id"
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))


_CONFIG: ConfigGobernanza | None = None


def configurar(registro_dir: str | Path, ruta_db: str | Path, modo: Modo | None = None, clave: str = "cliente_id") -> ConfigGobernanza:
    global _CONFIG
    modo = modo or os.environ.get("GOBERNANZA_MODO", "observar")  # despliegue seguro por defecto
    if modo not in ("observar", "bloquear"):
        raise ValueError(f"modo desconocido: {modo}")
    _CONFIG = ConfigGobernanza(Registro(registro_dir), str(ruta_db), modo, clave)
    with duckdb.connect(_CONFIG.ruta_db) as con:
        for ddl in _DDL:
            con.execute(ddl)
    return _CONFIG


def nueva_ejecucion() -> str:
    _config().run_id = str(uuid.uuid4())
    return _CONFIG.run_id


def _config() -> ConfigGobernanza:
    if _CONFIG is None:
        raise RuntimeError("gobernanza no configurada: llama a configurar() (el gate falla cerrado)")
    return _CONFIG


def gobernado(etapa: str, finalidad: str | None = None) -> Callable:
    def decorador(fn: Callable[..., pd.DataFrame]) -> Callable[..., pd.DataFrame]:
        @functools.wraps(fn)
        def envoltura(*args, **kwargs) -> pd.DataFrame:
            salida = fn(*args, **kwargs)
            entrada = args[0] if args and isinstance(args[0], pd.DataFrame) else None
            return _aplicar(salida, entrada, etapa, finalidad)
        envoltura.__gobernado__ = (etapa, finalidad)
        return envoltura
    return decorador


def _aplicar(salida: pd.DataFrame, entrada: pd.DataFrame | None, etapa: str, finalidad: str | None) -> pd.DataFrame:
    cfg = _config()
    pol = cfg.registro.activa()  # falla cerrado si no hay versión aprobada o fue alterada
    if finalidad is not None and finalidad not in pol.finalidades:
        raise ValueError(f"finalidad '{finalidad}' no está en la política activa v{pol.version}")
    completos = {r[cfg.clave]: r for r in entrada.to_dict(orient="records")} if entrada is not None else {}

    aceptados, filas_ok, decisiones = [], [], []
    accion = "observado" if cfg.modo == "observar" else "bloqueado"
    for i, fila in enumerate(salida.to_dict(orient="records")):
        registro, motivos = evaluar_registro(fila, pol, finalidad, completos.get(fila.get(cfg.clave)))
        if motivos:
            sujeto = seudonimizar(fila.get(cfg.clave))
            decisiones += [(cfg.run_id, etapa, finalidad, sujeto, accion, m) for m in motivos]
        else:
            filas_ok.append(i)
            if finalidad is not None:
                aceptados.append(aplicar_tratamientos(registro, pol, finalidad))

    no_declaradas = sorted(set(salida.columns) - set(pol.campos) - {f"consiente_{f}" for f in pol.finalidades})
    eliminadas = sorted(set(salida.columns) - set(pol.finalidades[finalidad].campos)) if finalidad else []

    if cfg.modo == "observar":
        resultado = salida
    elif finalidad is None:
        resultado = salida.iloc[filas_ok].reset_index(drop=True)
    else:
        resultado = pd.DataFrame(aceptados, columns=pol.finalidades[finalidad].campos)

    with duckdb.connect(cfg.ruta_db) as con:
        con.execute("INSERT INTO ejecuciones VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", [
            cfg.run_id, etapa, finalidad, cfg.modo, pol.version, pol.huella()[:12],
            version_contrato(pol, finalidad) if finalidad else None, len(salida), len(resultado),
            len(salida) - len(filas_ok), ",".join(no_declaradas), ",".join(eliminadas),
            datetime.now(timezone.utc).isoformat()])
        if decisiones:
            con.executemany("INSERT INTO decisiones VALUES (?,?,?,?,?,?)", decisiones)
    return resultado
