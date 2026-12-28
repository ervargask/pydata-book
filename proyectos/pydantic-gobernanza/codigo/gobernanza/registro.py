"""Registro versionado de políticas con aprobación humana obligatoria.

Reglas:
- Una versión publicada es inmutable: no se puede reescribir con otro contenido.
- Ninguna propuesta (humana o generada por IA) queda activa sin una aprobación registrada.
- La aprobación queda atada a la huella SHA-256 del contenido aprobado. Si el archivo se
  altera después, la versión deja de ser activable (PoliticaAlterada).
- La aprobación es operativa: no equivale a autorización ni validación jurídica.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .politica import PoliticaPrivacidad

ALCANCE = "Aprobación operativa del contrato de datos; no constituye validación ni autorización jurídica."


class PoliticaAlterada(RuntimeError):
    pass


class SinPoliticaActiva(RuntimeError):
    pass


class Decision(BaseModel):
    version: str
    huella: str
    decision: Literal["aprobada", "rechazada"]
    aprobador: str = Field(min_length=3)
    rol: str = Field(min_length=3)
    motivo: str = Field(min_length=5)
    fecha_utc: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    alcance: str = ALCANCE

    @field_validator("aprobador")
    @classmethod
    def no_agente(cls, v: str) -> str:
        # Guardia mínima: un agente no puede figurar como aprobador. No es autenticación.
        if v.lower().startswith(("agente", "agent", "llm", "ia:")):
            raise ValueError("la aprobación debe registrarla una persona, no un agente")
        return v


def _orden(version: str) -> tuple[int, ...]:
    return tuple(int(x) for x in version.split("."))


class Registro:
    def __init__(self, directorio: str | Path):
        self.dir = Path(directorio)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._decisiones = self.dir / "decisiones.jsonl"
        self._propuestas = self.dir / "propuestas.jsonl"

    def _ruta(self, version: str) -> Path:
        return self.dir / f"politica_v{version}.yaml"

    def proponer(self, politica: PoliticaPrivacidad, origen: str) -> Path:
        ruta = self._ruta(politica.version)
        if ruta.exists():
            if PoliticaPrivacidad.desde_yaml(ruta).huella() != politica.huella():
                raise ValueError(f"la versión {politica.version} ya existe con otro contenido: sube la versión")
            return ruta
        ruta.write_text(politica.a_yaml(), encoding="utf-8")
        with self._propuestas.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"version": politica.version, "huella": politica.huella(), "origen": origen,
                                "fecha_utc": datetime.now(timezone.utc).isoformat()}, ensure_ascii=False) + "\n")
        return ruta

    def decidir(self, version: str, decision: Literal["aprobada", "rechazada"], aprobador: str, rol: str, motivo: str) -> Decision:
        pol = PoliticaPrivacidad.desde_yaml(self._ruta(version))
        d = Decision(version=version, huella=pol.huella(), decision=decision, aprobador=aprobador, rol=rol, motivo=motivo)
        with self._decisiones.open("a", encoding="utf-8") as f:
            f.write(d.model_dump_json() + "\n")
        return d

    def decisiones(self) -> list[Decision]:
        if not self._decisiones.exists():
            return []
        return [Decision.model_validate_json(l) for l in self._decisiones.read_text(encoding="utf-8").splitlines() if l]

    def estado(self) -> dict[str, Decision]:
        """Última decisión por versión."""
        ultima: dict[str, Decision] = {}
        for d in self.decisiones():
            ultima[d.version] = d
        return ultima

    def activa(self) -> PoliticaPrivacidad:
        aprobadas = sorted((v for v, d in self.estado().items() if d.decision == "aprobada"), key=_orden)
        if not aprobadas:
            raise SinPoliticaActiva("no hay ninguna versión aprobada: nada se activa sin aprobación humana")
        version = aprobadas[-1]
        pol = PoliticaPrivacidad.desde_yaml(self._ruta(version))
        if pol.huella() != self.estado()[version].huella:
            raise PoliticaAlterada(f"politica_v{version}.yaml cambió después de aprobada")
        return pol
