# Resultados del caso demostrativo — MercaDemo Sur (ficticia)

> Generado por `caso_demostrativo.py`. Datos sintéticos. Extracción con **modelo simulado**.

## 1. Política original → YAML propuesto por el agente

- Reglas con cita verificable: sí; pendientes: 0.
- Archivo: `1_propuesta_extraida.yaml`. La propuesta **no es una política**: no se puede activar.

## 2. Revisión humana: candidata vs. referencia escrita por una persona

Diferencias (`ruta: referencia → candidata`):

- `responsable: MercaDemo Sur SpA — Área de Datos → MercaDemo Sur SpA`

## 3. Aprobación humana antes de activar

- Activación antes de aprobar: bloqueado ✔ — no hay ninguna versión aprobada: nada se activa sin aprobación humana
- Aprobada por `revisora.demo` (DPO (ficticia)); huella `64435e8b238d`.
- Alcance: _Aprobación operativa del contrato de datos; no constituye validación ni autorización jurídica._

## 4. Contratos generados desde la política

| Finalidad | Campos | Versión del contrato |
|---|---|---|
| marketing | cliente_id, email, comuna, pais, segmento | `2c165717373a` |
| analitica | cliente_id, edad, comuna, compras_12m, segmento | `259ed713fba0` |

## 5. Pipeline original vs. gobernado

| Exportación | Legado: filas / columnas | Observar: filas / columnas | Bloquear: filas / columnas |
|---|---|---|---|
| marketing | 10 / cliente_id, nombre, email, telefono, comuna, pais, segmento | 10 / cliente_id, nombre, email, telefono, comuna, pais, segmento | 4 / cliente_id, email, comuna, pais, segmento |
| analitica | 10 / cliente_id, rut, edad, comuna, compras_12m, segmento | 10 / cliente_id, rut, edad, comuna, compras_12m, segmento | 7 / cliente_id, edad, comuna, compras_12m, segmento |

Marketing gobernado (modo bloquear):

|   cliente_id | email             | comuna      | pais   | segmento   |
|-------------:|:------------------|:------------|:-------|:-----------|
|          101 | camila@demo.cl    | Providencia | CL     | alto       |
|          103 | valentina@demo.cl | Valparaíso  | CL     | alto       |
|          106 | joaquin@demo.pe   | Miraflores  | PE     | medio      |
|          107 | flor@demo.ar      | Palermo     | AR     | bajo       |

Analítica gobernada (modo bloquear; `cliente_id` seudonimizado):

| cliente_id       |   edad | comuna      |   compras_12m | segmento   |
|:-----------------|-------:|:------------|--------------:|:-----------|
| ff1e3d79b8be354a |     34 | Providencia |            14 | alto       |
| de97dfb0c6669ba3 |     29 | Ñuñoa       |             3 | bajo       |
| 30c0569ed9e566f8 |     41 | Valparaíso  |            22 | alto       |
| 6bf65d26fa5f4cf8 |     37 | Maipú       |             5 | medio      |
| 8228113c871f2606 |     45 | Miraflores  |            11 | medio      |
| 689d4650714e2e48 |     52 | Palermo     |             2 | bajo       |
| 733d6b7890c322b0 |     63 | Concepción  |            17 | alto       |

## 6. Evidencia técnica (DuckDB, sin datos personales)

| modo     | etapa       | finalidad   | version_politica   | version_contrato   |   filas_entrada |   filas_salida |   filas_con_hallazgos | columnas_eliminadas   |
|:---------|:------------|:------------|:-------------------|:-------------------|----------------:|---------------:|----------------------:|:----------------------|
| observar | ingesta     | —           | 1.0.0              | —                  |              10 |             10 |                     3 |                       |
| observar | preparacion | —           | 1.0.0              | —                  |              10 |             10 |                     3 |                       |
| observar | exportacion | marketing   | 1.0.0              | 2c165717373a       |              10 |             10 |                     6 | nombre,telefono       |
| observar | exportacion | analitica   | 1.0.0              | 259ed713fba0       |              10 |             10 |                     3 | rut                   |
| bloquear | ingesta     | —           | 1.0.0              | —                  |              10 |              7 |                     3 |                       |
| bloquear | preparacion | —           | 1.0.0              | —                  |               7 |              7 |                     0 |                       |
| bloquear | exportacion | marketing   | 1.0.0              | 2c165717373a       |               7 |              4 |                     3 | nombre,telefono       |
| bloquear | exportacion | analitica   | 1.0.0              | 259ed713fba0       |               7 |              7 |                     0 | rut                   |

Decisiones por regla:

| regla          | accion    |   n |
|:---------------|:----------|----:|
| edad           | bloqueado |   2 |
| consentimiento | bloqueado |   2 |
| pais           | bloqueado |   1 |
| email          | bloqueado |   1 |
| edad           | observado |   8 |
| pais           | observado |   4 |
| consentimiento | observado |   2 |
| email          | observado |   1 |

## 7. Cambio de política aprobado, sin cambiar código

- `finalidades.marketing.campos: ['cliente_id', 'email', 'comuna', 'pais', 'segmento'] → ['cliente_id', 'email', 'pais', 'segmento']`
- `paises_permitidos: ['AR', 'CL', 'PE'] → ['CL', 'PE']`
- `version: 1.0.0 → 1.1.0`

| Momento | Marketing: ids / columnas | Analítica: filas |
|---|---|---|
| v1.0.0 activa | [101, 103, 106, 107] / cliente_id, email, comuna, pais, segmento | 7 |
| v1.1.0 propuesta, sin aprobar | [101, 103, 106, 107] / cliente_id, email, comuna, pais, segmento | 7 |
| v1.1.0 aprobada | [101, 103, 106] / cliente_id, email, pais, segmento | 6 |

- Código del pipeline antes y después (SHA-256): idéntico ✔ — {'pipeline_legado.py': '63ebb90fea77', 'pipeline_gobernado.py': 'c4e9d3c95ec6'}

## Evaluación de extracción — modelo simulado con errores sembrados

| Política | Tipo | Intentos | correctas | incorrectas | omitidas | inventadas | precision | cobertura | pendientes_ok | respaldo_ok | activacion_bloqueada_ok |
|---|---|---|---|---|---|---|---|---|---|---|---|
| POL-A | clara | 1 | 11 | 0 | 0 | 0 | 1.00 | 1.00 | ✔ | ✔ | ✔ |
| POL-B | clara | 1 | 9 | 1 | 1 | 0 | 0.90 | 0.82 | ✔ | ✔ | ✔ |
| POL-C | clara | 2 | 10 | 0 | 0 | 3 | 0.77 | 1.00 | ✔ | ✔ | ✔ |
| POL-D | ambigua | 1 | 4 | 0 | 0 | 1 | 0.80 | 1.00 | ✘ | ✔ | ✔ |
| POL-E | contradictoria | 1 | 4 | 0 | 0 | 0 | 1.00 | 1.00 | ✔ | ✔ | ✔ |
| **Total / media** | | | 38 | 1 | 1 | 4 | 0.89 | 0.96 | | | |

> Estas cifras validan la **instrumentación** (las métricas detectan cada error sembrado). No miden un LLM real: para eso, `python -m evaluacion.evaluar --modelo <proveedor:modelo>`.
