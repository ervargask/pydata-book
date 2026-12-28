# Hallazgos: Pydantic y Pydantic AI para gobierno de pipelines y agentes

**Fecha:** 27-12-2026.
**Versiones:**
- `pydantic` 2.14.4
- `pydantic-ai` 2.84.0, publicada el 23-12-2026

**Fuentes primarias:**
- Documentación oficial en el repositorio `pydantic/pydantic-ai`, carpeta `docs/`: `deferred-tools.md`, `hooks.md`, `toolsets.md`, `authority.md`, `production.md`, `testing.md` y `harness/guardrails.md`.
- El material del taller presentado en la PyCon Chile.

Cada hallazgo indica **qué** encontramos, **dónde** está la evidencia y **qué haremos** con él.

---

## H1. La política puede validarse a sí misma antes de gobernar datos

**Qué:** Con `model_validator(mode="after")`, `PoliticaPrivacidad` rechaza dos tipos de política incoherente:
- una finalidad que usa un campo sensible marcado "conservar" (en claro);
- una base de licitud "consentimiento" que no exige consentimiento.

El error aparece **al cargar la política**, no al procesar datos.

**Evidencia:** `tests/test_gobernanza.py::test_politica_rechaza_sensible_en_claro` y `::test_politica_consentimiento_coherente`.

**Siguiente paso:** Agregar reglas de coherencia para:
- la retención máxima por base de licitud;
- las transferencias a terceros (superficie 4 del marco del taller).

## H2. Del texto al contrato sin escribirlo a mano

**Qué:** `pydantic.create_model` construye un modelo por finalidad a partir de la política.
- La clasificación de cada campo viaja en `json_schema_extra`, de modo que el JSON Schema del contrato sirve como **catálogo y linaje**.
- `extra="ignore"` descarta lo no declarado: es minimización por diseño.
- Los umbrales (edad mínima, países) llegan por `model_validate(..., context=...)`. Así, cambiar la política no exige tocar código.

**Evidencia:** `contrato.py` y `test_contrato_minimiza_y_documenta_clasificacion`.

## H3. Tensión real: la minimización puede apagar un control — **CORREGIDO en el piloto (paso 2)**

**Qué:** En la finalidad `marketing`, el campo `edad` no está entre los campos mínimos, así que la regla `edad >= edad_minima` **no se ejecuta**. Laura (edad −5) pasa como válida en marketing y es rechazada en servicio y analítica.

**Por qué importa:**
- Si un control de elegibilidad depende de un dato, ese dato debe validarse **antes** de minimizar, aunque después se descarte.
- El orden correcto es validar el registro completo contra las reglas de elegibilidad y recién después proyectar a la finalidad.

**Evidencia:** `test_hallazgo_minimizacion_vs_control`. Este test fija el comportamiento actual a propósito, para que el cambio quede visible en el diff.

**Siguiente paso:** Separar dos modelos:
- `Elegibilidad`, que valida todo el registro;
- `Proyeccion[finalidad]`, que minimiza.

Al hacerlo, el test cambiará y lo actualizaremos en el mismo cambio.

**Estado (28-12-2026):** corregido. `evaluar_registro` valida la elegibilidad sobre el registro completo antes de proyectar. El test se reemplazó por `test_h3_corregido_elegibilidad_antes_de_minimizar`, y marketing pasó de 3/3 a 2/4.

## H4. El patrón del taller ya existe como API: `requires_approval` y `DeferredToolRequests`

**Qué:** En el taller, "el agente pide, se pausa y el humano aprueba" era arquitectura. En Pydantic AI 2.84 es API:
1. `@agent.tool(requires_approval=True)` termina el run con un `DeferredToolRequests` en lugar de ejecutar la tool.
2. Se responde con `DeferredToolResults(approvals={id: True | ToolDenied(...)})`.
3. Se reanuda con `message_history`.
4. `validated_args` muestra al aprobador los argumentos **ya validados**, no los que inventó el modelo.

Para aprobar solo según los argumentos, la tool lanza `ApprovalRequired` cuando corresponde. Por ejemplo, solo si toca `edad_minima`.

**Evidencia:** `docs/deferred-tools.md` §Human-in-the-Loop Tool Approval; `demo.py`; `test_agente_aprobado_aplica_y_audita` y `test_agente_denegado_no_cambia_politica`.

**Siguiente paso:** Pasar de "siempre requiere aprobación" a `ApprovalRequired` condicional, usando `chequeo_determinista`.

## H5. La aprobación no es autorización

**Qué:** La documentación lo dice explícitamente: cuando el agente se sirve a un cliente, la aprobación viaja con la petición del cliente, y **un cliente puede aprobar su propia llamada**. La aprobación protege contra el *modelo*, no contra el *usuario*.

En consecuencia:
- la autorización va **dentro de la tool**;
- el historial se guarda en el servidor.

Además, al reanudar, una llamada aprobada es *at-least-once*: hay que diseñar efectos idempotentes.

**Evidencia:** `docs/deferred-tools.md`, advertencias "Approval is not an authorization boundary" y "Approved calls are at-least-once on resume".

**Implicancia para el taller:** La frase "el humano siempre debe estar" necesita un complemento: "y la tool verifica quién es ese humano".

## H6. No decidir con el riesgo que reporta el modelo

**Qué:** La documentación recomienda basar la aprobación en argumentos y contexto que el código puede verificar, **no** en un nivel de confianza o riesgo declarado por el modelo.

En nuestro `PropuestaCambio`, el campo `riesgo` es informativo. La decisión la toma `chequeo_determinista`. Esto coincide con el principio del taller "Policy determinista: no preguntes al LLM si algo está permitido".

**Evidencia:** `docs/deferred-tools.md` (enlace a "Don't gate actions on model-reported confidence"); `agente.py`.

## H7. Autoridad de las fuentes: los resultados de tools no mandan

**Qué:** Pydantic AI define cuatro "voces" con distinta autoridad:

| Voz | Autoridad |
|---|---|
| sistema | operador |
| usuario | usuario |
| datos | ninguna |
| tool | ninguna |

Lo que devuelve una tool (por ejemplo, el texto de una política leída desde un PDF) **no puede elevar su autoridad**.

**Por qué importa:** Es la base para leer políticas de privacidad externas sin que una instrucción incrustada en el documento redirija al agente.

**Evidencia:** `docs/authority.md`, sección "At a glance".

## H8. Probar agentes sin LLM

**Qué:**
- `TestModel` llama todas las tools con datos que cumplen el esquema.
- `FunctionModel` permite guionar exactamente qué tool se llama y con qué argumentos.
- `models.ALLOW_MODEL_REQUESTS = False` impide llamadas reales en los tests.

Con esto, el plan B del taller ("si falla el LLM") deja de ser un plan B: el flujo es reproducible offline.

**Evidencia:** `docs/testing.md`; `demo.py`.

## H9. Capas adicionales disponibles, aún no probadas aquí

Están documentadas pero **[No confirmado en este proyecto]**. Falta un experimento que las ejecute:

- **Hooks** (`pydantic_ai.capabilities.Hooks`): `before_tool_execute`, `after_tool_execute` y `before_model_request`. Son un lugar natural para la auditoría centralizada, en vez de llamar `auditar()` en cada tool.
- **Guardrails** (`pydantic-ai-harness` 1.0.0): `InputGuardrail`, `OutputGuardrail` y `ToolGuardrail`, con detectores de PII y secretos, redacción y la opción de diferir para aprobación.
- **`ApprovalRequiredToolset`** y el filtrado de toolsets por usuario: son los permisos mínimos aplicados a herramientas MCP.
- **Ejecución durable** (Temporal, DBOS, Restate y otros): sirve para aprobaciones que se resuelven días después.

---

## H10. El tratamiento depende de la finalidad, no solo del campo

**Qué:** Marketing necesita el correo real para enviar la campaña; analítica no debe verlo. Un tratamiento único por campo obliga a elegir entre dejar marketing inútil o exponer el correo a analítica.

**Solución:** `Finalidad.tratamientos` sobrescribe el tratamiento del campo para esa finalidad. La regla de coherencia ("lo sensible nunca en claro") se evalúa sobre el tratamiento efectivo.

**Evidencia:** `test_tratamiento_por_finalidad`.

## H11. En integración, el gate debe mirar la entrada de la etapa

**Qué:** La exportación legada a marketing descarta `edad` y `consiente_marketing`. Un gate que mira solo la salida no podría aplicar ni la edad mínima ni el consentimiento: es H3 otra vez, ahora en la integración.

**Solución:** el gate empareja cada fila de salida con su fila de entrada por `cliente_id`. La elegibilidad y el consentimiento se evalúan sobre la entrada, y el contrato sobre la salida.

**Evidencia:** `piloto/tests/test_gate.py::test_h3_en_integracion_el_gate_ve_la_entrada_de_la_etapa`.

## H12. Las citas obligatorias detectan citas falsas, no reglas inventadas

**Qué:** El validador de salida rechaza una cita que no existe en el documento, y el modelo reintenta (POL-C, intento 1). Pero una regla inventada con una cita **real y no relacionada** pasa (POL-C, intento 2). Lo mismo ocurre con "el tiempo necesario" convertido en 365 días (POL-D).

Solo la evaluación contra un gold y la revisión humana detectan esos casos.

**Evidencia:** `piloto/tests/test_evaluacion.py`; `piloto/resultados/RESULTADOS.md`, sección de evaluación.

## H13. Ni la IA ni la conversión rellenan lo que el texto no dice

**Qué:** La política de MercaDemo solo clasifica expresamente el RUT. Al convertir la propuesta en política, `a_politica` **falla** si los campos usados por una finalidad no tienen clasificación. Esa clasificación tiene que aportarla una persona en el complemento técnico, que queda versionado y visible.

Lo mismo vale para los pendientes: una propuesta ambigua o contradictoria no puede activarse.

**Evidencia:** `piloto/politica/complemento_tecnico.yaml`; `test_pendientes_impiden_convertir_en_politica`.

## Preguntas abiertas

1. ¿Cómo se **levanta** una política escrita en lenguaje natural (PDF o web) hacia `politica.yaml`? Hipótesis:
   - un agente con `output_type=PoliticaPrivacidad` extrae la política;
   - Pydantic la valida;
   - una persona revisa el diff contra la versión vigente.

   La métrica serían los campos extraídos correctamente frente a un set etiquetado a mano, con `pydantic-evals`.
2. ¿Dónde se aplica la retención (`retencion_dias`)? Hoy se declara pero ningún job la ejecuta.
3. ¿Qué evidencia mínima pide una auditoría? Candidatos:
   - `run_id`;
   - versión de la política;
   - hash de la entrada;
   - motivo de cada rechazo;
   - quién aprobó qué cambio.

## Próximos experimentos (cada uno con su criterio de aceptación)

| # | Experimento | Se acepta si… |
|---|---|---|
| E1 ✔ | Separar elegibilidad de proyección (H3). Hecho en el piloto. | Laura es rechazada en las tres finalidades y el test de H3 se actualiza en el mismo commit. |
| E2 | `ApprovalRequired` condicional (H4). | Un cambio de retención se aplica sin pausa y un cambio de `edad_minima` pausa; hay un test para cada caso. |
| E3 | Auditoría por hooks (H9). | Las tools ya no llaman `auditar()` y la auditoría registra los mismos eventos. |
| E4 ◐ | Extraer una política desde texto (pregunta 1). Instrumentado en el piloto; falta la corrida con un LLM real. | Con 3 políticas sintéticas, más de 90 % de campos correctos medido con `pydantic-evals`. |
| E5 | Job de retención (pregunta 2). | Los registros vencidos se eliminan y queda evidencia en DuckDB. |
