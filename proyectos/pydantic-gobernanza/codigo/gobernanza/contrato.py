"""Del texto de la política al contrato ejecutable.

`construir_contrato` genera, en tiempo de ejecución, un modelo Pydantic para una
finalidad concreta. Así el contrato deriva de la política y no se escribe a mano:
cambiar la política cambia el contrato.
"""
from __future__ import annotations

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationInfo, create_model, field_validator

from .politica import PoliticaPrivacidad

_TIPOS: dict[str, Any] = {
    "cliente_id": int,
    "nombre": str,
    "email": EmailStr,
    "edad": int,
    "pais": str,
    "rut": str,
    "salud": str,
}


class _Base(BaseModel):
    # extra="ignore": todo campo no declarado para la finalidad se descarta
    # (minimización por diseño). La política activa llega por el contexto de validación.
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


def construir_contrato(politica: PoliticaPrivacidad, finalidad: str) -> type[BaseModel]:
    fin = politica.finalidades[finalidad]
    campos: dict[str, Any] = {}
    for c in fin.campos:
        regla = politica.campos[c]
        tipo = _TIPOS[c]
        if c == "edad":
            tipo = Annotated[int, Field(ge=0, le=120)]
        # La clasificación viaja como metadato del esquema JSON (catálogo / linaje).
        campos[c] = (tipo, Field(json_schema_extra={"clasificacion": regla.clasificacion.value, "tratamiento": regla.tratamiento}))
    return create_model(f"Contrato_{finalidad}", __base__=_Base, **campos)
