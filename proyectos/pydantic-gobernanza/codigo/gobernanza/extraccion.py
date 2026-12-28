"""Extracción asistida: de una política escrita en lenguaje natural a una PROPUESTA de YAML.

Principios:
- El agente propone; nunca activa. La salida es `PropuestaPolitica`, no `PoliticaPrivacidad`.
- Toda regla debe llevar una cita textual que exista en el documento fuente. Lo que no
  tenga respaldo se rechaza (ModelRetry) antes de llegar a una persona.
- Lo ambiguo, contradictorio o ausente se declara como `pendiente`, no se rellena.
- Una propuesta con pendientes no se puede convertir en política (PropuestaIncompleta).
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext

from .politica import BaseLicitud, Clasificacion, PoliticaPrivacidad, TipoCampo, Tratamiento


class CampoExtraido(BaseModel):
    clasificacion: Clasificacion
    tratamiento: Tratamiento | None = None


class FinalidadExtraida(BaseModel):
    base_licitud: BaseLicitud | None = None
    campos: list[str] = Field(default_factory=list)
    retencion_dias: int | None = Field(default=None, gt=0)
    requiere_consentimiento: bool | None = None


class Cita(BaseModel):
    ruta: str = Field(description="ruta de la regla que respalda, p. ej. 'finalidades.marketing' o 'edad_minima'")
    texto: str = Field(description="fragmento LITERAL copiado del documento")


class Pendiente(BaseModel):
    ruta: str
    tipo: Literal["ambigua", "contradictoria", "ausente"]
    detalle: str


class PropuestaPolitica(BaseModel):
    responsable: str | None = None
    edad_minima: int | None = None
    paises_permitidos: list[str] = Field(default_factory=list, description="códigos ISO-3166 alfa-2")
    campos: dict[str, CampoExtraido] = Field(default_factory=dict)
    finalidades: dict[str, FinalidadExtraida] = Field(default_factory=dict)
    citas: list[Cita] = Field(default_factory=list)
    pendientes: list[Pendiente] = Field(default_factory=list)


class PropuestaIncompleta(ValueError):
    pass


# ---------------------------------------------------------------- hechos y respaldo
def hechos(p: PropuestaPolitica) -> dict[str, object]:
    """Aplana la propuesta en hechos comparables (ruta → valor). Omite lo no determinado."""
    h: dict[str, object] = {}
    if p.edad_minima is not None:
        h["edad_minima"] = p.edad_minima
    if p.paises_permitidos:
        h["paises_permitidos"] = tuple(sorted(x.upper() for x in p.paises_permitidos))
    for c, r in p.campos.items():
        h[f"campos.{c}.clasificacion"] = r.clasificacion.value
    for f, fin in p.finalidades.items():
        for k in ("base_licitud", "retencion_dias", "requiere_consentimiento"):
            v = getattr(fin, k)
            if v is not None:
                h[f"finalidades.{f}.{k}"] = v
        if fin.campos:
            h[f"finalidades.{f}.campos"] = tuple(sorted(fin.campos))
    return h


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[#*>`]", " ", t)).strip().lower()


def rutas_sin_respaldo(p: PropuestaPolitica, fuente: str) -> list[str]:
    """Rutas de hechos sin una cita literal verificable en la fuente (+ citas inexistentes)."""
    texto = _norm(fuente)
    validas = [c for c in p.citas if _norm(c.texto) and _norm(c.texto) in texto]
    problemas = [f"cita no encontrada en el documento: '{c.texto[:60]}'" for c in p.citas if c not in validas]
    for ruta in hechos(p):
        if not any(ruta == c.ruta or ruta.startswith(c.ruta + ".") for c in validas):
            problemas.append(ruta)
    return problemas


# ---------------------------------------------------------------- de propuesta a política
_TRATAMIENTO_CONSERVADOR = {"identificador": "seudonimizar", "sensible_id": "eliminar", "sensible": "eliminar",
                            "personal": "seudonimizar", "publico": "conservar"}


def a_politica(p: PropuestaPolitica, version: str, complemento: dict | None = None) -> PoliticaPrivacidad:
    """Convierte una propuesta COMPLETA en política candidata (aún sin aprobar).

    `complemento` es la capa técnica que agrega una persona (tipos, origen, tratamientos
    por finalidad, columnas de control). Lo no indicado recibe un tratamiento conservador.
    """
    if p.pendientes:
        raise PropuestaIncompleta(f"{len(p.pendientes)} pendientes sin resolver: " +
                                  "; ".join(f"{x.ruta} ({x.tipo})" for x in p.pendientes))
    faltan = [k for k in ("responsable", "edad_minima") if getattr(p, k) is None]
    faltan += [f"finalidades.{f}.{k}" for f, fin in p.finalidades.items()
               for k in ("base_licitud", "retencion_dias", "requiere_consentimiento") if getattr(fin, k) is None]
    if faltan or not p.paises_permitidos:
        raise PropuestaIncompleta(f"faltan valores: {faltan or ['paises_permitidos']}")
    comp = complemento or {}
    campos = {c: {"clasificacion": r.clasificacion.value,
                  "tratamiento": r.tratamiento or _TRATAMIENTO_CONSERVADOR[r.clasificacion.value],
                  **comp.get("campos", {}).get(c, {})} for c, r in p.campos.items()}
    for c, extra in comp.get("campos", {}).items():
        campos.setdefault(c, extra)
    finalidades = {f: {**fin.model_dump(), **comp.get("finalidades", {}).get(f, {})} for f, fin in p.finalidades.items()}
    return PoliticaPrivacidad.model_validate({
        "version": version, "responsable": p.responsable, "edad_minima": p.edad_minima,
        "paises_permitidos": sorted(x.upper() for x in p.paises_permitidos), "campos": campos, "finalidades": finalidades})


def diff_politicas(antes: PoliticaPrivacidad | None, despues: PoliticaPrivacidad) -> list[str]:
    """Diferencias legibles para la revisión humana (ruta: antes → después)."""
    def plano(d, pre=""):
        out = {}
        for k, v in d.items():
            if isinstance(v, dict):
                out |= plano(v, f"{pre}{k}.")
            else:
                out[f"{pre}{k}"] = v
        return out
    a = plano(antes.model_dump(mode="json")) if antes else {}
    b = plano(despues.model_dump(mode="json"))
    return [f"{k}: {a.get(k, '∅')} → {b.get(k, '∅')}" for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]


# ---------------------------------------------------------------- agente
INSTRUCCIONES = """Eres un analista de protección de datos. Lees una política de privacidad y
propones su estructura en PropuestaPolitica. Reglas:
1. Extrae SOLO lo que el texto dice. No completes con buenas prácticas ni con la ley.
2. Cada regla lleva una cita LITERAL (copiada tal cual) en `citas`, con la ruta que respalda.
3. Si un valor es vago ("el tiempo necesario"), déjalo vacío y agrega un pendiente 'ambigua'.
4. Si dos partes del texto se contradicen, deja el valor vacío y agrega un pendiente
   'contradictoria' citando ambas partes.
5. Si falta un dato necesario, agrega un pendiente 'ausente'.
6. Retención en días: 1 año = 365 días (12 meses = 365, 24 meses = 730, 3 años = 1095).
   Países en ISO alfa-2.
7. Nombres de campos: usa SOLO las columnas del catálogo que se te entrega.
8. Clave de cada finalidad: la primera palabra del título de su sección, en minúsculas y sin
   tildes (p. ej. "Analítica comercial" → analitica).
9. En `campos` registra solo los campos cuya clasificación el texto declara expresamente.
Tu propuesta será revisada por una persona; no se activa automáticamente."""

agente_extraccion = Agent(
    "test",
    deps_type=str,
    output_type=PropuestaPolitica,
    instructions=INSTRUCCIONES,
    retries={"output": 2},
)


@agente_extraccion.output_validator
def exigir_respaldo(ctx: RunContext[str], salida: PropuestaPolitica) -> PropuestaPolitica:
    faltan = rutas_sin_respaldo(salida, ctx.deps)
    if faltan:
        raise ModelRetry("Reglas sin cita literal verificable: " + "; ".join(faltan) +
                         ". Agrega la cita exacta del documento, elimina la regla o regístrala como pendiente.")
    return salida


def extraer(texto: str, modelo=None, columnas: list[str] | None = None) -> PropuestaPolitica:
    prompt = (f"Catálogo de columnas: {', '.join(columnas)}\n\n" if columnas else "") + texto
    if modelo is None:
        return agente_extraccion.run_sync(prompt, deps=texto).output
    with agente_extraccion.override(model=modelo):
        return agente_extraccion.run_sync(prompt, deps=texto).output
