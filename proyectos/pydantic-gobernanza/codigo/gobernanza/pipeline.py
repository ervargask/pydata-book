"""Pipeline gobernado: elegibilidad → contrato → minimizar/seudonimizar → evidencia."""
from __future__ import annotations

import hashlib
import hmac
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

import duckdb
import pandas as pd

from .contrato import evaluar_registro
from .politica import PoliticaPrivacidad

CLAVE_DEMO = "clave-de-laboratorio-no-usar-en-produccion"


def seudonimizar(valor: object, clave: str | None = None) -> str:
    # HMAC-SHA256 con clave. En producción la clave viene de un gestor de secretos.
    clave = clave or os.environ.get("GOBERNANZA_CLAVE_SEUDONIMO", CLAVE_DEMO)
    return hmac.new(clave.encode(), str(valor).encode(), hashlib.sha256).hexdigest()[:16]


def aplicar_tratamientos(registro: dict, politica: PoliticaPrivacidad, finalidad: str) -> dict:
    salida = {}
    for c, v in registro.items():
        t = politica.tratamiento(c, finalidad)
        if t == "conservar":
            salida[c] = v
        elif t == "seudonimizar":
            salida[c] = seudonimizar(v)
    return salida


@dataclass
class Resultado:
    run_id: str
    finalidad: str
    version_politica: str
    validos: pd.DataFrame
    rechazados: pd.DataFrame
    ts_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def resumen(self) -> dict:
        return {"run_id": self.run_id, "finalidad": self.finalidad, "version_politica": self.version_politica,
                "validos": len(self.validos), "rechazados": len(self.rechazados), "ts_utc": self.ts_utc}


def ejecutar(df: pd.DataFrame, politica: PoliticaPrivacidad, finalidad: str) -> Resultado:
    if finalidad not in politica.finalidades:
        raise ValueError(f"finalidad '{finalidad}' no declarada en la política")
    validos, rechazados = [], []
    for fila in df.to_dict(orient="records"):
        registro, motivos = evaluar_registro(fila, politica, finalidad)
        if motivos:
            rechazados.append({"cliente_id": fila.get("cliente_id"), "motivo": "; ".join(motivos)})
        else:
            validos.append(aplicar_tratamientos(registro, politica, finalidad))
    return Resultado(run_id=str(uuid.uuid4()), finalidad=finalidad, version_politica=politica.version,
                     validos=pd.DataFrame(validos), rechazados=pd.DataFrame(rechazados, columns=["cliente_id", "motivo"]))


def registrar_evidencia(res: Resultado, ruta_db: str = ":memory:") -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(ruta_db)
    con.execute("""CREATE TABLE IF NOT EXISTS pipeline_runs(run_id VARCHAR, finalidad VARCHAR, version_politica VARCHAR,
                   validos INTEGER, rechazados INTEGER, ts_utc VARCHAR)""")
    con.execute("CREATE TABLE IF NOT EXISTS rechazos(run_id VARCHAR, cliente_id BIGINT, motivo VARCHAR)")
    r = res.resumen
    con.execute("INSERT INTO pipeline_runs VALUES (?,?,?,?,?,?)",
                [r["run_id"], r["finalidad"], r["version_politica"], r["validos"], r["rechazados"], r["ts_utc"]])
    for row in res.rechazados.to_dict(orient="records"):
        con.execute("INSERT INTO rechazos VALUES (?,?,?)", [res.run_id, row["cliente_id"], row["motivo"]])
    return con
