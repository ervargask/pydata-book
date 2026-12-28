import pytest
from pydantic_ai import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from gobernanza.extraccion import (PropuestaIncompleta, PropuestaPolitica, a_politica, extraer, hechos,
                                   rutas_sin_respaldo)

FUENTE = """El club es solo para personas mayores de 18 años. Atendemos clientes residentes en Chile.
Con tu consentimiento te enviaremos ofertas por correo. Usamos tu correo. Conservaremos estos datos por 12 meses."""

BUENA = {
    "responsable": "Demo", "edad_minima": 18, "paises_permitidos": ["CL"],
    "campos": {"email": {"clasificacion": "personal"}},
    "finalidades": {"marketing": {"base_licitud": "consentimiento", "campos": ["email"], "retencion_dias": 365,
                                  "requiere_consentimiento": True}},
    "citas": [{"ruta": "edad_minima", "texto": "solo para personas mayores de 18 años"},
              {"ruta": "paises_permitidos", "texto": "residentes en Chile"},
              {"ruta": "campos", "texto": "Usamos tu correo"},
              {"ruta": "finalidades.marketing", "texto": "Con tu consentimiento te enviaremos ofertas por correo"}],
}


def test_respaldo_detecta_regla_inventada_y_cita_falsa():
    p = PropuestaPolitica.model_validate(BUENA)
    assert rutas_sin_respaldo(p, FUENTE) == []
    p2 = PropuestaPolitica.model_validate(BUENA | {"citas": BUENA["citas"][:3] + [{"ruta": "finalidades.marketing", "texto": "vendemos tus datos"}]})
    problemas = rutas_sin_respaldo(p2, FUENTE)
    assert any("no encontrada" in x for x in problemas) and "finalidades.marketing.base_licitud" in problemas


def test_agente_reintenta_cuando_falta_respaldo():
    intentos = []

    def modelo(messages, info: AgentInfo):
        intentos.append(1)
        datos = dict(BUENA)
        if len(intentos) == 1:  # 1er intento: inventa una finalidad sin cita
            datos = BUENA | {"finalidades": BUENA["finalidades"] | {"perfilamiento": {"base_licitud": "interes_legitimo"}}}
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, datos)])

    out = extraer(FUENTE, FunctionModel(modelo))
    assert len(intentos) == 2 and "perfilamiento" not in out.finalidades


def test_pendientes_impiden_convertir_en_politica():
    p = PropuestaPolitica.model_validate(BUENA | {"pendientes": [{"ruta": "finalidades.marketing.retencion_dias", "tipo": "ambigua", "detalle": "x"}]})
    with pytest.raises(PropuestaIncompleta, match="pendientes"):
        a_politica(p, "1.0.0")
    pol = a_politica(PropuestaPolitica.model_validate(BUENA), "1.0.0")
    assert pol.campos["email"].tratamiento == "seudonimizar"  # tratamiento conservador por defecto
    assert hechos(PropuestaPolitica.model_validate(BUENA))["finalidades.marketing.retencion_dias"] == 365
