import re

import duckdb
import pandas as pd
import pytest

from gobernado import pipeline_gobernado as gob
from gobernanza import gate
from gobernanza.registro import SinPoliticaActiva
from legado import pipeline_legado as legado


def _run(reg, tmp_path, ruta_datos, modo):
    db = tmp_path / f"evidencia_{modo}.duckdb"
    gate.configurar(reg.dir, db, modo=modo)
    return gob.ejecutar(ruta_datos), duckdb.connect(str(db))


def test_observar_no_cambia_la_salida_del_legado(registro_aprobado, tmp_path, ruta_datos):
    out, con = _run(registro_aprobado, tmp_path, ruta_datos, "observar")
    original = legado.ejecutar(ruta_datos)
    for k in original:
        pd.testing.assert_frame_equal(out[k], original[k])
    hallazgos = con.execute("select etapa, finalidad, filas_con_hallazgos from ejecuciones order by rowid").fetchall()
    assert hallazgos == [("ingesta", None, 3), ("preparacion", None, 3), ("exportacion", "marketing", 6), ("exportacion", "analitica", 3)]


def test_bloquear_aplica_consentimiento_elegibilidad_y_minimizacion(registro_aprobado, tmp_path, ruta_datos):
    out, _ = _run(registro_aprobado, tmp_path, ruta_datos, "bloquear")
    mk, an = out["marketing"], out["analitica"]
    assert sorted(mk["cliente_id"]) == [101, 103, 106, 107]           # sin 102/110 (consentimiento), 104 (email)
    assert list(mk.columns) == ["cliente_id", "email", "comuna", "pais", "segmento"]  # sin nombre ni teléfono
    assert mk["email"].str.contains("@").all()                         # marketing recibe el correo real
    assert len(an) == 7 and "rut" not in an.columns                    # sin 105/108/109; sin RUT
    assert not an["cliente_id"].astype(str).str.fullmatch(r"\d+").any()  # analítica seudonimizada


def test_h3_en_integracion_el_gate_ve_la_entrada_de_la_etapa(registro_aprobado, tmp_path, ruta_datos):
    # exportar_marketing descarta 'edad' y 'consiente_marketing'; aun así el gate los controla.
    gate.configurar(registro_aprobado.dir, tmp_path / "e.duckdb", modo="bloquear")
    df = legado.preparar_clientes(legado.cargar_clientes(ruta_datos))  # sin gate previo
    mk = gob.exportar_marketing(df)
    assert 105 not in set(mk["cliente_id"]) and 102 not in set(mk["cliente_id"])


def test_evidencia_sin_datos_personales(registro_aprobado, tmp_path, ruta_datos):
    _, con = _run(registro_aprobado, tmp_path, ruta_datos, "bloquear")
    texto = " ".join(str(v) for t in ("ejecuciones", "decisiones") for row in con.execute(f"select * from {t}").fetchall() for v in row)
    crudo = legado.cargar_clientes(ruta_datos)
    for col in ("email", "nombre", "rut", "telefono"):
        assert not any(str(v) in texto for v in crudo[col])
    assert not re.search(r"\w+@[\w-]+\.\w+", texto)  # ningún correo (el mensaje de Pydantic dice "@-sign")


def test_sin_politica_aprobada_falla_cerrado(tmp_path, ruta_datos):
    from gobernanza.registro import Registro
    gate.configurar(Registro(tmp_path / "vacio").dir, tmp_path / "e.duckdb", modo="observar")
    with pytest.raises(SinPoliticaActiva):
        gob.ejecutar(ruta_datos)
