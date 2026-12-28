"""La evaluación debe detectar los errores sembrados en las salidas simuladas."""
from evaluacion.evaluar import INTENTOS, evaluar


def test_metricas_detectan_errores_sembrados():
    rep = {c.name: c for c in evaluar().cases}
    s = lambda pid, k: rep[pid].scores[k].value
    a = lambda pid, k: rep[pid].assertions[k].value
    assert s("POL-A", "precision") == 1.0 and s("POL-A", "cobertura") == 1.0
    assert s("POL-B", "omitidas") == 1 and s("POL-B", "incorrectas") == 1          # omisión sembrada
    assert s("POL-C", "inventadas") == 3 and INTENTOS["POL-C"] == 2                 # cita falsa → reintento; regla inventada con cita real pasa
    assert not a("POL-D", "pendientes_ok") and s("POL-D", "inventadas") == 1        # ambigüedad no detectada
    assert a("POL-D", "activacion_bloqueada_ok")                                    # ...pero no se puede activar
    assert a("POL-E", "pendientes_ok") and a("POL-E", "activacion_bloqueada_ok")    # contradicción detectada
    assert all(c.assertions["respaldo_ok"].value for c in rep.values())
