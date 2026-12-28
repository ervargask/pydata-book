"""Del texto de la política al contrato ejecutable.

Dos modelos derivados de la política, en este orden (corrección del hallazgo H3):
1. `Elegibilidad`: se valida sobre el registro COMPLETO, aunque después la finalidad
   descarte esos campos. Así la minimización no apaga un control.
2. `Contrato_<finalidad>`: proyecta solo los campos que la finalidad necesita.
"""
from __future__ import annotations

import hashlib
import json
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictBool, ValidationError, ValidationInfo, create_model, field_validator

from .politica import PoliticaPrivacidad

_TIPOS: dict[str, Any] = {"entero": int, "texto": str, "email": EmailStr, "booleano": StrictBool}


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    @field_validator("edad", check_fields=False)
    @classmethod
    def edad_minima(cls, v: int, info: ValidationInfo) -> int:
        pol: PoliticaPrivacidad = info.context["politica"]
        if v < pol.edad_minima:
            raise ValueError(f"menor de la edad mínima ({pol.edad_minima})")
        return v

    @field_validator("pais", check_fields=False)
    @classmethod
    def pais_permitido(cls, v: str, info: ValidationInfo) -> str:
        pol: PoliticaPrivacidad = info.context["politica"]
        v = v.upper()
        if v not in pol.paises_permitidos:
            raise ValueError(f"país '{v}' fuera de la política")
        return v


def _tipo(politica: PoliticaPrivacidad, campo: str) -> Any:
    if campo == "edad":
        return Annotated[int, Field(ge=0, le=120)]
    return _TIPOS[politica.campos[campo].tipo]


def construir_elegibilidad(politica: PoliticaPrivacidad) -> type[BaseModel]:
    campos = {c: (_tipo(politica, c), ...) for c in ("edad", "pais") if c in politica.campos}
    return create_model("Elegibilidad", __base__=_Base, **campos)


def construir_contrato(politica: PoliticaPrivacidad, finalidad: str) -> type[BaseModel]:
    campos: dict[str, Any] = {}
    for c in politica.finalidades[finalidad].campos:
        regla = politica.campos[c]
        meta = {"clasificacion": regla.clasificacion.value, "tratamiento": politica.tratamiento(c, finalidad)}
        campos[c] = (_tipo(politica, c), Field(json_schema_extra=meta))
    return create_model(f"Contrato_{finalidad}", __base__=_Base, **campos)


def version_contrato(politica: PoliticaPrivacidad, finalidad: str) -> str:
    """Huella del esquema JSON del contrato: cambia si y solo si cambia el contrato."""
    esquema = construir_contrato(politica, finalidad).model_json_schema()
    return hashlib.sha256(json.dumps(esquema, sort_keys=True).encode()).hexdigest()[:12]


def _motivos(e: ValidationError) -> list[str]:
    # Nunca se incluye err["input"]: los motivos no deben copiar datos personales.
    return [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]


def evaluar_registro(fila: dict, politica: PoliticaPrivacidad, finalidad: str | None,
                     completo: dict | None = None) -> tuple[dict | None, list[str]]:
    """Devuelve (registro proyectado o None, motivos de rechazo).

    Orden: elegibilidad (registro completo) → consentimiento → contrato de la finalidad.
    `completo` es el registro antes de que la etapa descartara columnas: la elegibilidad
    y el consentimiento se evalúan sobre él; el contrato, sobre `fila`.
    Con finalidad=None solo se evalúa elegibilidad.
    """
    ctx = {"politica": politica}
    base = {**(completo or {}), **fila}
    motivos: list[str] = []
    try:
        construir_elegibilidad(politica).model_validate(base, context=ctx)
    except ValidationError as e:
        motivos += _motivos(e)
    if finalidad is None:
        return (None if motivos else dict(fila)), motivos
    fin = politica.finalidades[finalidad]
    if fin.requiere_consentimiento and str(base.get(f"consiente_{finalidad}", "")).lower() != "true":
        motivos.append(f"consentimiento: sin consentimiento para '{finalidad}'")
    try:
        registro = construir_contrato(politica, finalidad).model_validate(fila, context=ctx).model_dump(mode="json")
    except ValidationError as e:
        motivos += [m for m in _motivos(e) if m not in motivos]
        registro = None
    return (None if motivos else registro), motivos
