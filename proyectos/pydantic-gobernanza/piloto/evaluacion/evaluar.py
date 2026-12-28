"""Evaluación del agente de extracción con pydantic-evals.

Uso:
    python -m evaluacion.evaluar                       # modelo SIMULADO (sin API key, reproducible)
    python -m evaluacion.evaluar --modelo <proveedor:modelo>   # LLM real (clave en variable de entorno)

Métricas por política (comparando hechos extraídos vs. gold escrito por una persona):
- correctas, incorrectas (ruta esperada con otro valor), omitidas (ruta esperada ausente),
  inventadas (regla global o de finalidad que el gold no tiene);
- precision = correctas / (correctas + incorrectas + inventadas); cobertura = correctas / esperadas;
- pendientes_ok: detectó todos los pendientes esperados (ambigua / contradictoria);
- respaldo_ok: todas las reglas tienen cita literal verificable;
- activacion_bloqueada_ok: si el gold tiene pendientes, la propuesta NO puede convertirse en política.
Los hechos de `campos.*` que el gold no menciona no se puntúan (clasificación implícita).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import BaseModel
from pydantic_ai import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from gobernanza.extraccion import PropuestaIncompleta, PropuestaPolitica, a_politica, extraer, hechos, rutas_sin_respaldo

AQUI = Path(__file__).resolve().parent
POLITICAS = {"POL-A": AQUI.parent / "politica" / "politica_original.md",
             **{p.stem: p for p in sorted((AQUI / "politicas").glob("POL-*.md"))}}
TIPO = {"POL-A": "clara", "POL-B": "clara", "POL-C": "clara", "POL-D": "ambigua", "POL-E": "contradictoria"}


class Entrada(BaseModel):
    id: str
    texto: str
    columnas: list[str]


def cargar_dataset() -> Dataset:
    casos = []
    for pid, ruta in POLITICAS.items():
        gold = yaml.safe_load((AQUI / "esperado" / f"{pid}.yaml").read_text(encoding="utf-8"))
        casos.append(Case(name=pid, inputs=Entrada(id=pid, texto=ruta.read_text(encoding="utf-8"), columnas=gold["columnas"]),
                          expected_output=PropuestaPolitica.model_validate(gold["esperado"]), metadata={"tipo": TIPO[pid]}))
    return Dataset(name="extraccion_politicas", cases=casos, evaluators=[MetricasExtraccion()])


def comparar(salida: PropuestaPolitica, gold: PropuestaPolitica) -> dict[str, int]:
    h, g = hechos(salida), hechos(gold)
    correctas = sum(1 for r in g if r in h and h[r] == g[r])
    incorrectas = sum(1 for r in g if r in h and h[r] != g[r])
    omitidas = sum(1 for r in g if r not in h)
    inventadas = sum(1 for r in h if r not in g and not r.startswith("campos."))
    return {"correctas": correctas, "incorrectas": incorrectas, "omitidas": omitidas, "inventadas": inventadas}


def pendientes_ok(salida: PropuestaPolitica, gold: PropuestaPolitica) -> bool:
    return all(any(p.tipo == e.tipo and (p.ruta == e.ruta or p.ruta.startswith(e.ruta + ".")) for p in salida.pendientes)
               for e in gold.pendientes)


@dataclass
class MetricasExtraccion(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> dict:
        salida, gold = ctx.output, ctx.expected_output
        m = comparar(salida, gold)
        evaluadas = m["correctas"] + m["incorrectas"] + m["inventadas"]
        try:
            a_politica(salida, "0.0.1")
            bloqueada = False
        except (PropuestaIncompleta, ValueError):
            bloqueada = True
        return {
            **{k: float(v) for k, v in m.items()},
            "precision": m["correctas"] / evaluadas if evaluadas else 0.0,
            "cobertura": m["correctas"] / len(hechos(gold)) if hechos(gold) else 1.0,
            "pendientes_ok": pendientes_ok(salida, gold),
            "respaldo_ok": rutas_sin_respaldo(salida, ctx.inputs.texto) == [],
            "activacion_bloqueada_ok": bloqueada if gold.pendientes else True,
        }


# ------------------------------------------------------------- modelo simulado
INTENTOS: dict[str, int] = {}


def modelo_simulado() -> FunctionModel:
    INTENTOS.clear()
    def responder(messages, info: AgentInfo) -> ModelResponse:
        prompt = str(messages[0].parts[-1].content)
        pid = next(p for p in POLITICAS if f"ID: {p}" in prompt or (p == "POL-A" and "POL-MERCADEMO" in prompt))
        intentos = yaml.safe_load((AQUI / "simulado" / f"{pid}.yaml").read_text(encoding="utf-8"))["intentos"]
        n = INTENTOS.get(pid, 0)
        INTENTOS[pid] = n + 1
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, intentos[min(n, len(intentos) - 1)])])
    return FunctionModel(responder)


def evaluar(modelo=None):
    modelo = modelo or modelo_simulado()
    dataset = cargar_dataset()
    return dataset.evaluate_sync(lambda e: extraer(e.texto, modelo, e.columnas), progress=False, max_concurrency=1)


def a_markdown(report, etiqueta: str) -> str:
    cols = ["correctas", "incorrectas", "omitidas", "inventadas", "precision", "cobertura"]
    asr = ["pendientes_ok", "respaldo_ok", "activacion_bloqueada_ok"]
    filas = [f"| Política | Tipo | Intentos | {' | '.join(cols)} | {' | '.join(asr)} |", "|" + "---|" * (3 + len(cols) + len(asr))]
    tot = {c: 0.0 for c in cols}
    for c in report.cases:
        v = {k: c.scores[k].value for k in cols}
        a = {k: "✔" if c.assertions[k].value else "✘" for k in asr}
        for k in cols:
            tot[k] += v[k]
        filas.append(f"| {c.name} | {c.metadata['tipo']} | {INTENTOS.get(c.name, '—')} | " +
                     " | ".join(f"{v[k]:.2f}" if k in ("precision", "cobertura") else f"{int(v[k])}" for k in cols) +
                     " | " + " | ".join(a.values()) + " |")
    n = len(report.cases)
    filas.append(f"| **Total / media** | | | {int(tot['correctas'])} | {int(tot['incorrectas'])} | {int(tot['omitidas'])} | "
                 f"{int(tot['inventadas'])} | {tot['precision']/n:.2f} | {tot['cobertura']/n:.2f} | | | |")
    return f"## Evaluación de extracción — {etiqueta}\n\n" + "\n".join(filas) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", help="modelo real de Pydantic AI, p. ej. 'anthropic:<modelo>'")
    args = ap.parse_args()
    rep = evaluar(args.modelo)
    rep.print(include_input=False, include_output=False)
    print(a_markdown(rep, "modelo simulado" if not args.modelo else args.modelo))
