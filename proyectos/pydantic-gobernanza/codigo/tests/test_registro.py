from pathlib import Path

import pytest
from pydantic import ValidationError

from gobernanza.politica import PoliticaPrivacidad
from gobernanza.registro import PoliticaAlterada, Registro, SinPoliticaActiva

POL = PoliticaPrivacidad.desde_yaml(Path(__file__).resolve().parent.parent / "politica.yaml")


def _v(pol, version, **cambios):
    data = pol.model_dump(mode="json") | {"version": version} | cambios
    return PoliticaPrivacidad.model_validate(data)


def test_propuesta_sin_aprobacion_no_se_activa(tmp_path):
    reg = Registro(tmp_path)
    reg.proponer(POL, origen="agente-extraccion")
    with pytest.raises(SinPoliticaActiva):
        reg.activa()


def test_aprobacion_activa_y_nueva_version_reemplaza(tmp_path):
    reg = Registro(tmp_path)
    reg.proponer(POL, "humano")
    reg.decidir("1.0.0", "aprobada", "revisora.demo", "DPO", "revisada contra el texto")
    assert reg.activa().version == "1.0.0"
    reg.proponer(_v(POL, "1.1.0", edad_minima=21), "humano")
    assert reg.activa().version == "1.0.0"  # propuesta sin aprobar no cambia nada
    reg.decidir("1.1.0", "aprobada", "revisora.demo", "DPO", "sube edad mínima")
    assert reg.activa().edad_minima == 21


def test_rechazo_posterior_revierte_a_version_anterior(tmp_path):
    reg = Registro(tmp_path)
    for v in ("1.0.0", "1.1.0"):
        reg.proponer(_v(POL, v), "humano")
        reg.decidir(v, "aprobada", "revisora.demo", "DPO", "aprobada para piloto")
    reg.decidir("1.1.0", "rechazada", "revisora.demo", "DPO", "revocada por error")
    assert reg.activa().version == "1.0.0"


def test_version_inmutable_y_alteracion_detectada(tmp_path):
    reg = Registro(tmp_path)
    ruta = reg.proponer(POL, "humano")
    with pytest.raises(ValueError, match="ya existe"):
        reg.proponer(_v(POL, "1.0.0", edad_minima=10), "humano")
    reg.decidir("1.0.0", "aprobada", "revisora.demo", "DPO", "ok para piloto")
    ruta.write_text(ruta.read_text().replace("edad_minima: 18", "edad_minima: 0"))
    with pytest.raises(PoliticaAlterada):
        reg.activa()


def test_un_agente_no_puede_aprobar(tmp_path):
    reg = Registro(tmp_path)
    reg.proponer(POL, "agente-extraccion")
    with pytest.raises(ValidationError, match="persona"):
        reg.decidir("1.0.0", "aprobada", "agente-extraccion", "bot", "me autoapruebo")
