"""Caso demostrativo reproducible: MercaDemo Sur (ficticia).

    cd proyectos/pydantic-gobernanza/piloto
    PYTHONPATH=.:../codigo python caso_demostrativo.py

Genera en resultados/: YAML propuesto, diff de revisión, registro con aprobación, contratos,
antes/después, evidencia, cambio de política y evaluación. Sin API key (modelo simulado).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")

import duckdb
import yaml

from evaluacion.evaluar import a_markdown, evaluar, modelo_simulado
from gobernado import pipeline_gobernado as gob
from gobernanza import gate
from gobernanza.contrato import construir_contrato, version_contrato
from gobernanza.extraccion import a_politica, diff_politicas, extraer, rutas_sin_respaldo
from gobernanza.politica import PoliticaPrivacidad
from gobernanza.registro import Registro, SinPoliticaActiva
from legado import pipeline_legado as legado

AQUI = Path(__file__).resolve().parent
OUT = AQUI / "resultados"
DATOS = AQUI / "datos" / "clientes_mercademo.csv"
COLUMNAS = ["cliente_id", "rut", "nombre", "email", "telefono", "edad", "comuna", "pais", "compras_12m", "segmento"]



def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def tabla(df) -> str:
    return df.to_markdown(index=False) if len(df) else "_(vacío)_"


def correr(modo: str, db: Path) -> dict:
    gate.configurar(OUT / "registro", db, modo=modo)
    gate.nueva_ejecucion()
    return gob.ejecutar(DATOS)


def main() -> None:
    md: list[str] = []
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "contratos").mkdir(parents=True)
    db = OUT / "evidencia.duckdb"
    codigo = {p.name: sha(p) for p in (AQUI / "legado" / "pipeline_legado.py", AQUI / "gobernado" / "pipeline_gobernado.py")}

    # 1. Política original → propuesta extraída (agente, modelo simulado)
    texto = (AQUI / "politica" / "politica_original.md").read_text(encoding="utf-8")
    propuesta = extraer(texto, modelo_simulado(), COLUMNAS)
    (OUT / "1_propuesta_extraida.yaml").write_text(yaml.safe_dump(propuesta.model_dump(mode="json"), allow_unicode=True, sort_keys=False), encoding="utf-8")
    md += ["# Resultados del caso demostrativo — MercaDemo Sur (ficticia)", "",
           "> Generado por `caso_demostrativo.py`. Datos sintéticos. Extracción con **modelo simulado**.", "",
           "## 1. Política original → YAML propuesto por el agente", "",
           f"- Reglas con cita verificable: {'sí' if not rutas_sin_respaldo(propuesta, texto) else 'NO'}; pendientes: {len(propuesta.pendientes)}.",
           "- Archivo: `1_propuesta_extraida.yaml`. La propuesta **no es una política**: no se puede activar.", ""]

    # 2. Propuesta + complemento técnico humano → política candidata; diff contra la referencia
    complemento = yaml.safe_load((AQUI / "politica" / "complemento_tecnico.yaml").read_text(encoding="utf-8"))
    candidata = a_politica(propuesta, "1.0.0", complemento)
    referencia = PoliticaPrivacidad.desde_yaml(AQUI / "politica" / "politica_mercademo_referencia.yaml")
    diff = diff_politicas(referencia, candidata)
    md += ["## 2. Revisión humana: candidata vs. referencia escrita por una persona", "",
           "Diferencias (`ruta: referencia → candidata`):", "", *(f"- `{d}`" for d in diff or ["(ninguna)"]), ""]

    # 3. Registro: proponer, intentar activar, aprobar
    reg = Registro(OUT / "registro")
    reg.proponer(candidata, origen="agente-extraccion (modelo simulado) + complemento técnico humano")
    try:
        reg.activa()
        bloqueo = "ERROR: se activó sin aprobación"
    except SinPoliticaActiva as e:
        bloqueo = f"bloqueado ✔ — {e}"
    dec = reg.decidir("1.0.0", "aprobada", "revisora.demo", "DPO (ficticia)", "Revisada contra politica_original.md; diferencias con la referencia revisadas y aceptadas")
    md += ["## 3. Aprobación humana antes de activar", "", f"- Activación antes de aprobar: {bloqueo}",
           f"- Aprobada por `{dec.aprobador}` ({dec.rol}); huella `{dec.huella[:12]}`.", f"- Alcance: _{dec.alcance}_", ""]

    # 4. Contratos validados
    md += ["## 4. Contratos generados desde la política", "", "| Finalidad | Campos | Versión del contrato |", "|---|---|---|"]
    for f in candidata.finalidades:
        (OUT / "contratos" / f"contrato_{f}_v1.0.0.schema.json").write_text(
            json.dumps(construir_contrato(candidata, f).model_json_schema(), indent=2, ensure_ascii=False), encoding="utf-8")
        md.append(f"| {f} | {', '.join(candidata.finalidades[f].campos)} | `{version_contrato(candidata, f)}` |")
    md.append("")

    # 5. Antes / después
    original = legado.ejecutar(DATOS)
    observado = correr("observar", db)
    bloqueado = correr("bloquear", db)
    md += ["## 5. Pipeline original vs. gobernado", "",
           "| Exportación | Legado: filas / columnas | Observar: filas / columnas | Bloquear: filas / columnas |", "|---|---|---|---|"]
    for k in original:
        f = lambda d: f"{len(d[k])} / {', '.join(d[k].columns)}"
        md.append(f"| {k} | {f(original)} | {f(observado)} | {f(bloqueado)} |")
    md += ["", "Marketing gobernado (modo bloquear):", "", tabla(bloqueado["marketing"]), "",
           "Analítica gobernada (modo bloquear; `cliente_id` seudonimizado):", "", tabla(bloqueado["analitica"]), ""]

    # 6. Evidencia
    con = duckdb.connect(str(db))
    ej = con.execute("""select modo, etapa, coalesce(finalidad,'—') finalidad, version_politica, version_contrato,
                        filas_entrada, filas_salida, filas_con_hallazgos, columnas_eliminadas from ejecuciones order by rowid""").df().fillna("—")
    reglas = con.execute("""select regexp_extract(motivo, '^([^:]+):', 1) regla, accion, count(*) n
                            from decisiones group by all order by accion, n desc""").df()
    con.close()
    md += ["## 6. Evidencia técnica (DuckDB, sin datos personales)", "", tabla(ej), "", "Decisiones por regla:", "", tabla(reglas), ""]

    # 7. Cambio de política aprobado → cambia el comportamiento, no el código
    v11 = PoliticaPrivacidad.model_validate(candidata.model_dump(mode="json") | {
        "version": "1.1.0", "paises_permitidos": ["CL", "PE"],
        "finalidades": candidata.model_dump(mode="json")["finalidades"] | {"marketing": candidata.model_dump(mode="json")["finalidades"]["marketing"] | {"campos": ["cliente_id", "email", "pais", "segmento"]}}})
    reg.proponer(v11, origen="humano: decisión comercial de no atender AR y minimizar comuna en marketing")
    sin_aprobar = correr("bloquear", db)
    reg.decidir("1.1.0", "aprobada", "revisora.demo", "DPO (ficticia)", "Excluye AR y quita comuna de marketing")
    aprobada = correr("bloquear", db)
    codigo_despues = {p.name: sha(p) for p in (AQUI / "legado" / "pipeline_legado.py", AQUI / "gobernado" / "pipeline_gobernado.py")}
    md += ["## 7. Cambio de política aprobado, sin cambiar código", "", *(f"- `{d}`" for d in diff_politicas(candidata, v11)), "",
           "| Momento | Marketing: ids / columnas | Analítica: filas |", "|---|---|---|",
           f"| v1.0.0 activa | {sorted(bloqueado['marketing']['cliente_id'])} / {', '.join(bloqueado['marketing'].columns)} | {len(bloqueado['analitica'])} |",
           f"| v1.1.0 propuesta, sin aprobar | {sorted(sin_aprobar['marketing']['cliente_id'])} / {', '.join(sin_aprobar['marketing'].columns)} | {len(sin_aprobar['analitica'])} |",
           f"| v1.1.0 aprobada | {sorted(aprobada['marketing']['cliente_id'])} / {', '.join(aprobada['marketing'].columns)} | {len(aprobada['analitica'])} |", "",
           f"- Código del pipeline antes y después (SHA-256): {'idéntico ✔' if codigo == codigo_despues else 'CAMBIÓ ✘'} — {codigo_despues}", ""]

    # 8. Evaluación del agente
    md += [a_markdown(evaluar(), "modelo simulado con errores sembrados"),
           "> Estas cifras validan la **instrumentación** (las métricas detectan cada error sembrado). "
           "No miden un LLM real: para eso, `python -m evaluacion.evaluar --modelo <proveedor:modelo>`.", ""]
    (OUT / "RESULTADOS.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
