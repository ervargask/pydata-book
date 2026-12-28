from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from gobernanza.contrato import construir_contrato
from gobernanza.demo import correr
from gobernanza.pipeline import ejecutar, registrar_evidencia
from gobernanza.politica import PoliticaPrivacidad

AQUI = Path(__file__).resolve().parent.parent
POL = PoliticaPrivacidad.desde_yaml(AQUI / "politica.yaml")
DF = pd.read_csv(AQUI.parent / "datos" / "clientes_sinteticos.csv")


# --- 1. La política se valida a sí misma -----------------------------------
def test_politica_rechaza_sensible_en_claro():
    data = POL.model_dump(mode="json")
    data["campos"]["salud"]["tratamiento"] = "conservar"
    data["finalidades"]["analitica"]["campos"].append("salud")
    with pytest.raises(ValidationError, match="sensible"):
        PoliticaPrivacidad.model_validate(data)


def test_politica_consentimiento_coherente():
    data = POL.model_dump(mode="json")
    data["finalidades"]["marketing"]["requiere_consentimiento"] = False
    with pytest.raises(ValidationError, match="consentimiento"):
        PoliticaPrivacidad.model_validate(data)


# --- 2. El contrato deriva de la política ----------------------------------
def test_contrato_minimiza_y_documenta_clasificacion():
    C = construir_contrato(POL, "marketing")
    assert set(C.model_fields) == {"cliente_id", "email", "pais"}
    esquema = C.model_json_schema()
    assert esquema["properties"]["email"]["clasificacion"] == "personal"


# --- 3. El pipeline decide por finalidad -----------------------------------
@pytest.mark.parametrize("finalidad,validos,rechazados", [("servicio", 2, 4), ("marketing", 2, 4), ("analitica", 3, 3)])
def test_conteos_por_finalidad(finalidad, validos, rechazados):
    r = ejecutar(DF, POL, finalidad)
    assert (len(r.validos), len(r.rechazados)) == (validos, rechazados)


def test_sin_datos_sensibles_ni_identidad_en_claro():
    r = ejecutar(DF, POL, "servicio")
    assert not {"nombre", "rut", "salud"} & set(r.validos.columns)
    assert not r.validos["email"].str.contains("@").any()


def test_h3_corregido_elegibilidad_antes_de_minimizar():
    # H3 corregido: Laura (edad -5) era válida en 'marketing' porque 'edad' no es campo
    # de esa finalidad. Ahora la elegibilidad se valida sobre el registro completo.
    r = ejecutar(DF, POL, "marketing")
    assert 3 in set(r.rechazados["cliente_id"])
    assert "edad" not in r.validos.columns  # y la minimización se mantiene


def test_tratamiento_por_finalidad():
    data = POL.model_dump(mode="json")
    data["finalidades"]["marketing"]["tratamientos"] = {"email": "conservar"}
    pol = PoliticaPrivacidad.model_validate(data)
    assert ejecutar(DF, pol, "marketing").validos["email"].str.contains("@").all()
    assert not ejecutar(DF, pol, "servicio").validos["email"].str.contains("@").any()


def test_evidencia_duckdb():
    r = ejecutar(DF, POL, "servicio")
    con = registrar_evidencia(r)
    assert con.execute("select validos, rechazados, version_politica from pipeline_runs").fetchone() == (2, 4, "1.0.0")
    assert con.execute("select count(*) from rechazos").fetchone()[0] == 4


# --- 4. El agente propone; la persona aprueba ------------------------------
def test_agente_aprobado_aplica_y_audita():
    salida, deps = correr(aprobar=True)
    assert deps.politica.finalidades["marketing"].retencion_dias == 180
    eventos = [e["evento"] for e in deps.auditoria]
    assert eventos.index("aprobacion_concedida") < eventos.index("cambio_aplicado")
    assert salida.riesgo == "bajo"


def test_agente_denegado_no_cambia_politica():
    _, deps = correr(aprobar=False)
    assert deps.politica.finalidades["marketing"].retencion_dias == 365
    assert "cambio_aplicado" not in [e["evento"] for e in deps.auditoria]
