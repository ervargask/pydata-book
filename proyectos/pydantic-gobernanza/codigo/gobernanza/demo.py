"""Demo reproducible sin API key: un 'LLM' guionado con FunctionModel recorre el
flujo Request → Plan → Simulación → Aplicar (pausa) → Humano → Auditoría.

Ejecutar:  python -m gobernanza.demo
Para usar un modelo real, reemplaza FunctionModel por p. ej. 'anthropic:<modelo>'
con la clave en una variable de entorno (nunca en el código).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from pydantic_ai import DeferredToolRequests, DeferredToolResults, ModelResponse, TextPart, ToolCallPart, ToolDenied
from pydantic_ai.models.function import AgentInfo, FunctionModel

from .agente import DepsGobierno, PropuestaCambio, agente, chequeo_determinista
from .politica import PoliticaPrivacidad

AQUI = Path(__file__).resolve().parent.parent
CAMBIO = {"ruta": "finalidades.marketing.retencion_dias", "valor": 180}


def llm_guionado(messages, info: AgentInfo) -> ModelResponse:
    n = len([m for m in messages if m.kind == "response"])
    if n == 0:
        return ModelResponse(parts=[ToolCallPart("leer_politica", {}),
                                    ToolCallPart("simular_cambio", {**CAMBIO, "finalidad": "marketing"})])
    if n == 1:
        return ModelResponse(parts=[ToolCallPart("aplicar_cambio", CAMBIO)])
    salida = info.output_tools[0].name
    return ModelResponse(parts=[ToolCallPart(salida, {
        "solicitud": "Reducir la retención de marketing a 180 días",
        "ruta": CAMBIO["ruta"], "valor_actual": 365, "valor_propuesto": CAMBIO["valor"],
        "justificacion": "Minimización temporal: la finalidad no necesita 365 días.", "riesgo": "bajo"})])


def correr(aprobar: bool = True) -> tuple[object, DepsGobierno]:
    deps = DepsGobierno(politica=PoliticaPrivacidad.desde_yaml(AQUI / "politica.yaml"),
                        datos=pd.read_csv(AQUI.parent / "datos" / "clientes_sinteticos.csv"), usuario="eric.demo")
    with agente.override(model=FunctionModel(llm_guionado)):
        r1 = agente.run_sync("Reduce la retención de marketing a 180 días", deps=deps)
        assert isinstance(r1.output, DeferredToolRequests), "aplicar_cambio debe pausar el run"
        resultados = DeferredToolResults()
        for call in r1.output.approvals:
            args = r1.output.validated_args[call.tool_call_id]
            protegido, motivo = chequeo_determinista(args["ruta"])
            deps.auditar("aprobacion_solicitada", ruta=args["ruta"], protegido=protegido, motivo=motivo)
            resultados.approvals[call.tool_call_id] = True if aprobar else ToolDenied("Rechazado por el responsable")
            deps.auditar("aprobacion_" + ("concedida" if aprobar else "denegada"), tool_call_id=call.tool_call_id)
        r2 = agente.run_sync(message_history=r1.all_messages(), deferred_tool_results=resultados, deps=deps)
    return r2.output, deps


if __name__ == "__main__":
    salida, deps = correr(aprobar=True)
    assert isinstance(salida, PropuestaCambio)
    print("PROPUESTA:", salida.model_dump_json(indent=2))
    print("RETENCIÓN VIGENTE:", deps.politica.finalidades["marketing"].retencion_dias)
    print("AUDITORÍA:")
    for e in deps.auditoria:
        print(" ", json.dumps(e, ensure_ascii=False, default=str))
