"""La política de privacidad como modelo Pydantic validado.

Idea central: la política no es un PDF; es un objeto tipado que se valida a sí mismo
(coherencia interna) antes de gobernar cualquier dato.
"""
from __future__ import annotations

import hashlib
from enum import Enum
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Clasificacion(str, Enum):
    publico = "publico"
    identificador = "identificador"
    personal = "personal"
    sensible_id = "sensible_id"
    sensible = "sensible"


Tratamiento = Literal["conservar", "seudonimizar", "eliminar"]
BaseLicitud = Literal["consentimiento", "contrato", "obligacion_legal", "interes_legitimo"]
TipoCampo = Literal["entero", "texto", "email", "booleano"]
SENSIBLES = (Clasificacion.sensible, Clasificacion.sensible_id)


class ReglaCampo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    clasificacion: Clasificacion
    tratamiento: Tratamiento
    tipo: TipoCampo = "texto"
    origen: Literal["fuente", "derivado"] = "fuente"


class Finalidad(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    base_licitud: BaseLicitud
    campos: list[str] = Field(min_length=1)
    retencion_dias: int = Field(gt=0, le=3650)
    requiere_consentimiento: bool
    # El tratamiento depende de la finalidad: marketing necesita el correo real,
    # analítica no. Este mapa sobrescribe el tratamiento por defecto del campo.
    tratamientos: dict[str, Tratamiento] = Field(default_factory=dict)

    @model_validator(mode="after")
    def consentimiento_coherente(self) -> "Finalidad":
        if self.base_licitud == "consentimiento" and not self.requiere_consentimiento:
            raise ValueError("base 'consentimiento' exige requiere_consentimiento=true")
        fuera = set(self.tratamientos) - set(self.campos)
        if fuera:
            raise ValueError(f"tratamientos para campos que la finalidad no usa: {sorted(fuera)}")
        return self


class PoliticaPrivacidad(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    responsable: str
    edad_minima: int = Field(ge=0, le=21)
    paises_permitidos: list[str] = Field(min_length=1)
    campos: dict[str, ReglaCampo]
    finalidades: dict[str, Finalidad]

    @field_validator("paises_permitidos")
    @classmethod
    def normalizar_paises(cls, v: list[str]) -> list[str]:
        return sorted({x.strip().upper() for x in v})  # el orden no es una diferencia de política

    def tratamiento(self, campo: str, finalidad: str) -> Tratamiento:
        return self.finalidades[finalidad].tratamientos.get(campo, self.campos[campo].tratamiento)

    @model_validator(mode="after")
    def coherencia(self) -> "PoliticaPrivacidad":
        for nombre, fin in self.finalidades.items():
            desconocidos = set(fin.campos) - set(self.campos)
            if desconocidos:
                raise ValueError(f"finalidad '{nombre}' usa campos no declarados: {sorted(desconocidos)}")
            for c in fin.campos:
                # Un dato sensible nunca viaja en claro, en ninguna finalidad.
                if self.campos[c].clasificacion in SENSIBLES and self.tratamiento(c, nombre) == "conservar":
                    raise ValueError(f"campo sensible '{c}' no puede conservarse en claro (finalidad '{nombre}')")
        return self

    def huella(self) -> str:
        """SHA-256 del contenido canónico: identifica exactamente qué se aprobó."""
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()

    @classmethod
    def desde_yaml(cls, ruta: str | Path) -> "PoliticaPrivacidad":
        return cls.model_validate(yaml.safe_load(Path(ruta).read_text(encoding="utf-8")))

    def a_yaml(self) -> str:
        return yaml.safe_dump(self.model_dump(mode="json", exclude_defaults=False), allow_unicode=True, sort_keys=False)
