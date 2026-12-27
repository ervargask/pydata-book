"""Pipeline gobernado: validar → minimizar → seudonimizar → evidenciar.

Cada ejecución deja evidencia en DuckDB: run_id, versión de la política,
finalidad, conteos y cada rechazo con su motivo.
"""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

import duckdb
import pandas as pd
from pydantic import ValidationError

from .contrato import construir_contrato
from .politica import PoliticaPrivacidad


def seudonimizar(valor: object, sal: str) -> str:
    # Seudonimización con sal (HMAC simplificado para el laboratorio).
    # En producción: HMAC con clave en un gestor de secretos y rotación.
    return hashlib.sha256(f"{sal}:{valor}".encode()).hexdigest()[:16]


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


def ejecutar(df: pd.DataFrame, politica: PoliticaPrivacidad, finalidad: str, sal: str = "sal-de-laboratorio") -> Resultado:
    if finalidad not in politica.finalidades:
        raise ValueError(f"finalidad '{finalidad}' no declarada en la política")
    fin = politica.finalidades[finalidad]
    Contrato = construir_contrato(politica, finalidad)
    validos, rechazados = [], []
    for fila in df.to_dict(orient="records"):
        motivos: list[str] = []
        if fin.requiere_consentimiento and not bool(fila.get(f"consiente_{finalidad}", False)):
            motivos.append(f"sin consentimiento para '{finalidad}'")
        try:
            registro = Contrato.model_validate(fila, context={"politica": politica}).model_dump(mode="json")
        except ValidationError as e:
            motivos += [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
            registro = None
        if motivos:
            rechazados.append({"cliente_id": fila.get("cliente_id"), "motivo": "; ".join(motivos)})
            continue
        for c, v in list(registro.items()):
            trat = politica.campos[c].tratamiento
            if trat == "seudonimizar":
                registro[c] = seudonimizar(v, sal)
            elif trat == "eliminar":
                registro.pop(c)
        validos.append(registro)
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
