# Pydantic y Pydantic AI para gobernar pipelines y agentes

Proyecto de investigación en Python dentro de *pydata-book*. Tiene tres preguntas.

1. ¿Cómo convierte Pydantic una **política de privacidad** en controles ejecutables sobre un pipeline de datos?
2. ¿Cómo estructura Pydantic AI un **agente** que propone cambios sin imponerlos?
3. ¿Qué evidencia queda de cada decisión?

**Punto de partida.** El material del taller "Construye pipelines con IA: de básico a agente Zero Trust" (Pandas, Pydantic, DuckDB, pytest e IA con aprobación humana), presentado en la PyCon Chile.

Este proyecto toma ese taller y lo lleva un paso más allá. En el taller la política estaba escrita a mano en el código. Aquí la política es un **archivo versionado**, y de ella se derivan el contrato, la minimización, la seudonimización y los gates.

## Mapa

```mermaid
flowchart LR
    P[politica.yaml<br/>campos · clasificación<br/>finalidades · base de licitud<br/>retención] -->|PoliticaPrivacidad<br/>se valida a sí misma| C[construir_contrato<br/>modelo Pydantic<br/>por finalidad]
    D[(datos sintéticos)] --> V{Contrato.model_validate<br/>+ consentimiento}
    C --> V
    V -->|válido| M[minimizar · seudonimizar<br/>· eliminar]
    V -->|rechazo + motivo| R[cuarentena]
    M --> E[(DuckDB<br/>pipeline_runs · rechazos)]
    R --> E
    A[Agente Pydantic AI<br/>deps tipadas · tools<br/>salida PropuestaCambio] -->|simular_cambio| V
    A -->|aplicar_cambio<br/>requires_approval| H{{Persona aprueba / niega}}
    H -->|aprobado| P
    H --> L[auditoría]
```

## Piloto: pipeline legado gobernado sin reescribirlo

`piloto/` es el caso demostrativo: MercaDemo Sur SpA, retail **ficticio** con datos sintéticos. Incluye:
- extracción asistida de la política en texto a YAML, con citas obligatorias;
- aprobación humana antes de activar, con registro versionado;
- un gate no invasivo con modos observar y bloquear;
- evidencia en DuckDB sin datos personales;
- un cambio de política que altera el comportamiento sin tocar código;
- la evaluación del agente con `pydantic-evals`.

Ver [`piloto/README.md`](piloto/README.md) y [`piloto/resultados/RESULTADOS.md`](piloto/resultados/RESULTADOS.md).

## Cómo correrlo

```bash
cd proyectos/pydantic-gobernanza/codigo
```

```bash
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
```

```bash
python -m pytest -q
```

```bash
PYDANTIC_AI_NO_BANNER=1 python -m gobernanza.demo
```

El demo **no necesita API key**. El "LLM" es un guion hecho con `FunctionModel`, de modo que el flujo completo se puede reproducir en clase y en CI. Para usar un modelo real, pasa `model=` en `agente.override(...)` y deja la clave en una variable de entorno, nunca en el código.

## Qué hay

| Archivo | Qué demuestra |
|---|---|
| `codigo/politica.yaml` | La política como código: clasificación por campo, finalidades con base de licitud, campos mínimos y retención. |
| `codigo/gobernanza/politica.py` | `PoliticaPrivacidad` rechaza políticas incoherentes: un dato sensible en claro, o la base "consentimiento" sin exigir consentimiento. |
| `codigo/gobernanza/contrato.py` | `create_model` genera el contrato de cada finalidad. `extra="ignore"` minimiza. La política llega por `context=` a los validadores. |
| `codigo/gobernanza/pipeline.py` | Validar, minimizar, seudonimizar y dejar evidencia en DuckDB con `run_id` y versión de la política. |
| `codigo/gobernanza/agente.py` | Agente con `deps_type`, tools pequeñas, salida `PropuestaCambio` y `aplicar_cambio(requires_approval=True)`. |
| `codigo/gobernanza/demo.py` | El ciclo completo: solicitud, simulación, pausa (`DeferredToolRequests`), decisión humana, aplicación y auditoría. |
| `codigo/gobernanza/registro.py` | Registro versionado: versiones inmutables y aprobación humana atada a la huella SHA-256. |
| `codigo/gobernanza/gate.py` | Gate no invasivo (`@gobernado`), con modos observar y bloquear, y evidencia sin datos personales. |
| `codigo/gobernanza/extraccion.py` | Agente de extracción: propuesta con citas literales, pendientes y conversión que falla cerrado. |
| `codigo/tests/` | 20 pruebas del núcleo (más 9 en `piloto/tests/`). |
| `investigacion/hallazgos.md` | Hallazgos con fuente, preguntas abiertas y próximos experimentos. |

Resultados esperados con `datos/clientes_sinteticos.csv` (6 filas, todas ficticias):

| Finalidad | Válidos | Rechazados |
|---|---|---|
| servicio | 2 | 4 |
| marketing | 2 | 4 |
| analitica | 3 | 3 |

## Versiones verificadas (27-12-2026, PyPI)

- `pydantic` 2.14.4
- `pydantic-ai-slim` 2.84.0
- `duckdb` 2.0.1
- `pandas` 3.1.2
- `pydantic-evals` 2.84.0
- Python 3.13

Para no depender de Pydantic AI 2.x en clase, `requirements.txt` fija estas versiones.

## Límites

- Es un **laboratorio con datos sintéticos**. No es cumplimiento normativo.
- Pydantic valida forma y reglas. No reemplaza ni la autorización ni el juicio legal.
- La seudonimización usa SHA-256 con sal fija. En producción corresponde HMAC con la clave en un gestor de secretos.
- La aprobación humana de Pydantic AI protege contra que el **modelo** actúe solo. No es una frontera de autorización frente a un cliente no confiable (ver hallazgo H5).
