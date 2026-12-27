"""La política de privacidad como modelo Pydantic validado.

Idea central: la política no es un PDF; es un objeto tipado que se valida a sí
mismo (coherencia interna) antes de gobernar cualquier dato.
"""
from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Clasificacion(str, Enum):
    publico = "publico"
    identificador = "identificador"
    personal = "personal"
    sensible_id = "sensible_id"
    sensible = "sensible"


Tratamiento = Literal["conservar", "seudonimizar", "eliminar"]
BaseLicitud = Literal["consentimiento", "contrato", "obligacion_legal", "interes_legitimo"]


class ReglaCampo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    clasificacion: Clasificacion
    tratamiento: Tratamiento


class Finalidad(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    base_licitud: BaseLicitud
    campos: list[str] = Field(min_length=1)
    retencion_dias: int = Field(gt=0, le=3650)
    requiere_consentimiento: bool

    @model_validator(mode="after")
    def consentimiento_coherente(self) -> "Finalidad":
        # Si la base es el consentimiento, la finalidad debe exigirlo.
        if self.base_licitud == "consentimiento" and not self.requiere_consentimiento:
            raise ValueError("base 'consentimiento' exige requiere_consentimiento=true")
        return self


class PoliticaPrivacidad(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    responsable: str
    edad_minima: int = Field(ge=0, le=21)
    paises_permitidos: list[str] = Field(min_length=1)
    campos: dict[str, ReglaCampo]
    finalidades: dict[str, Finalidad]

    @model_validator(mode="after")
    def coherencia(self) -> "PoliticaPrivacidad":
        for nombre, fin in self.finalidades.items():
            desconocidos = set(fin.campos) - set(self.campos)
            if desconocidos:
                raise ValueError(f"finalidad '{nombre}' usa campos no declarados: {sorted(desconocidos)}")
            for c in fin.campos:
                regla = self.campos[c]
                # Un dato sensible nunca viaja en claro en ninguna finalidad.
                if regla.clasificacion in (Clasificacion.sensible, Clasificacion.sensible_id) and regla.tratamiento == "conservar":
                    raise ValueError(f"campo sensible '{c}' no puede conservarse en claro (finalidad '{nombre}')")
        return self

    @classmethod
    def desde_yaml(cls, ruta: str | Path) -> "PoliticaPrivacidad":
        return cls.model_validate(yaml.safe_load(Path(ruta).read_text(encoding="utf-8")))
