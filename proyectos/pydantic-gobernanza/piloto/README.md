# Piloto: gobernar un pipeline legado sin reconstruirlo

**Caso:** MercaDemo Sur SpA, un retail chileno **ficticio** con datos 100 % sintéticos.

**Pregunta:** ¿puede una empresa agregar una capa de gobernanza derivada de su política de privacidad a un pipeline que ya funciona, sin reescribirlo?

**Respuesta del piloto:** sí. Basta con una línea de integración por etapa y una política versionada que solo se activa con aprobación humana. Los límites están al final.

Patrón: **DATO → CONTRATO → CONTROL → EVIDENCIA → DECISIÓN**.

```mermaid
flowchart LR
    T[politica_original.md<br/>texto legal] -->|agente Pydantic AI<br/>citas obligatorias| PR[PropuestaPolitica<br/>YAML propuesto]
    PR -->|+ complemento técnico humano<br/>a_politica falla si hay pendientes| CA[Política candidata]
    CA -->|proponer| RG[(Registro versionado)]
    H{{Persona: DPO}} -->|aprueba con huella SHA-256| RG
    RG -->|activa| G
    subgraph Pipeline legado sin cambios
      L1[cargar] --> L2[preparar] --> L3[exportar marketing / analítica]
    end
    G[gate gobernado<br/>observar / bloquear] -.una línea por etapa.- L1 & L2 & L3
    G --> EV[(DuckDB<br/>evidencia sin PII)]
```

## Cómo correrlo

```bash
cd proyectos/pydantic-gobernanza/piloto
```

```bash
pip install -r ../codigo/requirements.txt
```

```bash
python -m pytest -q
```

```bash
PYTHONPATH=.:../codigo python caso_demostrativo.py
```

```bash
PYTHONPATH=.:../codigo python -m evaluacion.evaluar --modelo <proveedor:modelo>
```

- **Tests** (`pytest`): 9 en el piloto. Los 3 del pipeline legado siguen intactos.
- **Caso demostrativo** (`caso_demostrativo.py`): regenera todo `resultados/`.
- **Evaluación** (`evaluacion.evaluar`): por defecto usa un modelo simulado. Con `--modelo` corre contra un LLM real, con la clave en una variable de entorno.

## Entregables

| Entregable | Dónde |
|---|---|
| Política original | `politica/politica_original.md` |
| YAML propuesto por el agente | `resultados/1_propuesta_extraida.yaml` |
| YAML de referencia escrito por una persona | `politica/politica_mercademo_referencia.yaml` |
| Complemento técnico humano | `politica/complemento_tecnico.yaml` |
| Política aprobada y versionada (v1.0.0, v1.1.0) y log de decisiones | `resultados/registro/` |
| Contrato validado (JSON Schema con clasificación por campo) | `resultados/contratos/` |
| Pipeline original | `legado/pipeline_legado.py` (sin cambios) |
| Pipeline gobernado | `gobernado/pipeline_gobernado.py` (4 líneas de integración) |
| Resultados antes/después, evidencia, cambio de política y evaluación | `resultados/RESULTADOS.md` |
| Limitaciones y riesgos | este archivo, al final |

## Resultados clave (de `resultados/RESULTADOS.md`)

| Exportación | Legado | Gobernado (bloquear) |
|---|---|---|
| Marketing | 10 filas; incluye nombre y teléfono; sin filtro de consentimiento | 4 filas; solo `cliente_id, email, comuna, pais, segmento` |
| Analítica | 10 filas; incluye RUT | 7 filas; sin RUT; `cliente_id` seudonimizado |

- **Modo observar:** la salida es idéntica byte a byte a la del legado (hay un test que lo comprueba) y queda registrado lo que se habría bloqueado. Sirve para medir el impacto antes de activar.
- **Cambio de política v1.0.0 → v1.1.0** (excluir AR y quitar `comuna` de marketing):
  - mientras la propuesta no está aprobada, no cambia nada;
  - al aprobarla, el cliente 107 (AR) sale de ambas exportaciones y marketing pierde `comuna`;
  - el **SHA-256 del código del pipeline es idéntico** antes y después.
- **Evidencia:** cada ejecución deja versión de la política, huella, versión del contrato, conteos y columnas eliminadas. Cada decisión deja seudónimo, regla y acción. **No se guarda ningún correo, nombre, RUT ni teléfono** (hay un test que lo comprueba).

## Evaluación del agente de extracción

Son 5 políticas sintéticas:
- 3 claras;
- 1 ambigua ("adultos", "el tiempo necesario");
- 1 contradictoria (consentimiento en §3 frente a interés legítimo en §6).

Cada una tiene un gold escrito por una persona. Las métricas son:
- correctas, incorrectas, omitidas e **inventadas**;
- precisión y cobertura;
- si detectó los pendientes, si cada regla tiene cita literal y si la activación queda bloqueada.

**Importante:** los números publicados vienen de un **modelo simulado con errores sembrados**. Validan que la instrumentación detecta cada tipo de error. **No miden un LLM real.** Esa corrida queda pendiente, porque requiere una API key que no existe en este entorno.

## Guion para taller (≈20 minutos)

1. **El problema** (3 min): `empresa.md` y la salida del legado. Marketing recibe a todos, con nombre y teléfono.
2. **De texto a contrato** (5 min): la política en texto, la propuesta del agente con citas y el diff de revisión. Mostrar POL-C: la cita falsa se rechaza, pero la regla inventada con una cita real pasa. Por eso existe la evaluación.
3. **Nada se activa solo** (3 min): sin aprobación el gate falla cerrado; la aprobación queda atada a la huella.
4. **Observar → bloquear** (5 min): misma salida en observar; en bloquear, la tabla antes/después y la evidencia en DuckDB.
5. **La política manda** (4 min): se aprueba v1.1.0, cambia el comportamiento y el hash del código no cambia.

## Limitaciones y riesgos

| # | Limitación o riesgo | Mitigación o siguiente paso |
|---|---|---|
| 1 | La evaluación usa un modelo simulado: no hay cifras de un LLM real. | Correr `--modelo` con al menos 2 modelos y publicar la comparación. |
| 2 | El validador de citas detecta citas falsas, **no** reglas inventadas con una cita real (POL-C, POL-D). | Revisión humana obligatoria, evaluación con gold, y citas por valor (no solo por finalidad). |
| 3 | 5 políticas pequeñas y un solo anotador del gold: no es estadísticamente representativo. | Ampliar a 20 o más políticas sintéticas con doble anotación. |
| 4 | El aprobador es un texto, no una identidad autenticada. La guardia "no agente" es por nombre y es trivial evadirla. | Identidad real (SSO), firma de la decisión y separación de funciones. |
| 5 | La aprobación es operativa: **no es una validación jurídica**. Ninguna salida del LLM equivale a una autorización legal. | Revisión legal fuera del sistema, referenciada en la decisión. |
| 6 | La cuarentena guarda solo seudónimo y motivo. Corregir un registro exige volver al sistema fuente. | Es una decisión deliberada (minimización). Evaluar una cuarentena cifrada con plazo. |
| 7 | Quien tiene la clave puede revertir el HMAC de `cliente_id`. En el demo la clave es fija. | Clave en un gestor de secretos, con rotación y acceso restringido. |
| 8 | La retención se declara pero no se ejecuta. | Experimento E5: un job de retención con evidencia. |
| 9 | El gate empareja la entrada y la salida por `cliente_id`. Con duplicados o con cambio de clave, puede emparejar mal. | Validar la unicidad de la clave en la ingesta y registrar el emparejamiento fallido. |
| 10 | Validación fila a fila en Python, sin medición de rendimiento. | Medir con 10⁵ y 10⁶ filas; validar en lotes (`TypeAdapter`) o con Polars. |
| 11 | El registro vive en archivos: sin control de concurrencia ni de acceso. | Base de datos con control de acceso y log inmutable. |
| 12 | En modo observar, un mismo registro aparece en cada etapa, así que los conteos se repiten. | Agregar por sujeto y por ejecución en el reporte. |
| 13 | El texto de la política es sintético y no fue revisado contra la Ley 21.719. | No usarlo como modelo legal. |
