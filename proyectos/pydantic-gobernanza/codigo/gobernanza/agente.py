"""Agente gobernado con Pydantic AI: propone cambios a la política, no los impone.

Capas (charla, diapositiva "Tres capas que no debes mezclar"):
1. Pydantic valida el dato y la política.
2. Pydantic AI estructura al agente: instrucciones, deps tipadas, tools y salida tipada.
3. El gobierno decide: chequeo determinista + simulación + aprobación humana + auditoría.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, Field, ValidationError
from pydantic_ai import Agent, DeferredToolRequests, RunContext

from .pipeline import ejecutar
from .politica import PoliticaPrivacidad

# Campos de la política que el agente nunca puede tocar sin una persona (deny by default).
PROTEGIDOS = {"edad_minima", "campos"}


class PropuestaCambio(BaseModel):
    """El 'formulario de cambio' que el agente debe completar (salida estructurada)."""
    solicitud: str
    ruta: str = Field(description="clave de la política, p. ej. 'finalidades.marketing.retencion_dias'")
    valor_actual: Any = None
    valor_propuesto: Any
    justificacion: str
    riesgo: Literal["bajo", "medio", "alto"]


@dataclass
class DepsGobierno:
    politica: PoliticaPrivacidad
    datos: pd.DataFrame
    usuario: str
    auditoria: list[dict] = field(default_factory=list)

    def auditar(self, evento: str, **detalle: Any) -> None:
        self.auditoria.append({"ts_utc": datetime.now(timezone.utc).isoformat(), "usuario": self.usuario,
                               "evento": evento, **detalle})


def _aplicar(politica: PoliticaPrivacidad, ruta: str, valor: Any) -> PoliticaPrivacidad:
    data = politica.model_dump(mode="json")
    nodo = data
    partes = ruta.split(".")
    for p in partes[:-1]:
        nodo = nodo[p]
    nodo[partes[-1]] = valor
    return PoliticaPrivacidad.model_validate(data)  # la política candidata se revalida entera


def chequeo_determinista(ruta: str) -> tuple[bool, str]:
    """Decide con código, no con el modelo, si el cambio necesita aprobación humana."""
    raiz = ruta.split(".")[0]
    if raiz in PROTEGIDOS:
        return True, f"'{raiz}' es un campo protegido"
    if ruta.endswith("base_licitud") or ruta.endswith("requiere_consentimiento"):
        return True, "cambia la base de licitud o el consentimiento"
    return False, "cambio de bajo impacto"


agente = Agent(
    "test",  # el modelo real se inyecta con agent.override(model=...) o al ejecutar
    deps_type=DepsGobierno,
    output_type=[PropuestaCambio, DeferredToolRequests],
    instructions=(
        "Eres un asistente de gobierno de datos. Lees la política, simulas el efecto de un cambio "
        "y lo propones en el formulario PropuestaCambio. Nunca afirmes que un cambio está aplicado "
        "si la herramienta no lo confirmó."
    ),
)


@agente.tool
def leer_politica(ctx: RunContext[DepsGobierno]) -> str:
    """Devuelve la política vigente en JSON."""
    ctx.deps.auditar("leer_politica")
    return ctx.deps.politica.model_dump_json()


@agente.tool
def simular_cambio(ctx: RunContext[DepsGobierno], ruta: str, valor: int | str | bool | list[str], finalidad: str) -> str:
    """Ejecuta el pipeline con la política actual y con la candidata y devuelve el delta."""
    try:
        candidata = _aplicar(ctx.deps.politica, ruta, valor)
    except (KeyError, TypeError, ValidationError) as e:
        ctx.deps.auditar("simulacion_invalida", ruta=ruta, error=str(e)[:200])
        return f"cambio inválido: {e}"
    antes = ejecutar(ctx.deps.datos, ctx.deps.politica, finalidad).resumen
    despues = ejecutar(ctx.deps.datos, candidata, finalidad).resumen
    delta = {"antes": antes, "despues": despues}
    ctx.deps.auditar("simulacion", ruta=ruta, valor=valor, finalidad=finalidad,
                     antes=(antes["validos"], antes["rechazados"]), despues=(despues["validos"], despues["rechazados"]))
    return json.dumps(delta)


@agente.tool(requires_approval=True)
def aplicar_cambio(ctx: RunContext[DepsGobierno], ruta: str, valor: int | str | bool | list[str]) -> str:
    """Aplica el cambio. Siempre requiere aprobación humana (deferred tool)."""
    requiere, motivo = chequeo_determinista(ruta)
    nueva = _aplicar(ctx.deps.politica, ruta, valor)
    ctx.deps.politica = nueva
    ctx.deps.auditar("cambio_aplicado", ruta=ruta, valor=valor, motivo_control=motivo, protegido=requiere)
    return f"aplicado: {ruta} = {valor!r} (política revalidada)"
