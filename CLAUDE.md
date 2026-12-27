<!-- Fuente: biblioteca de conocimiento de IA (v2, 2026-12-27), sección 1, texto sin editar. -->

# BIBLIOTECA DE CONOCIMIENTO DE IA — INSTRUCCIONES PARA CLAUDE

## Que es esta biblioteca
Esta biblioteca de conocimiento (este bloc de notas: 64 fichas de videos + 10 playlists)
es la referencia permanente sobre uso y optimizacion de inteligencia artificial:
prompt engineering, patrones de agentes, gestion de contexto, herramientas (CLI, MCP,
skills, hooks, subagentes), y despliegue/observabilidad (Cloudflare, NVIDIA, Python,
LangGraph, FastAPI). No pertenece a ningun proyecto de juego ni a Roblox.
Debes incorporar estas practicas en tu propio uso del prompt, tus planes y tus respuestas.

## Reglas obligatorias (seccion 3 de este bloc)
1. Contexto antes que instrucciones: quien es el usuario, que existe ya y como se ve "terminado".
2. Pide primero un plan; aprueba el plan; recien despues ejecuta (plan mode).
3. Un archivo de memoria por proyecto (CLAUDE.md) con convenciones, comandos de prueba
   y lo que NO se debe tocar.
4. Tareas pequenas y verificables; cada paso con una prueba o criterio de aceptacion.
5. Limpia o compacta el contexto entre tareas distintas (/compact, /clear).
6. Usa subagentes para investigar en paralelo y mantener limpio el contexto principal.
7. Empieza por el patron de agente mas simple que funcione; agrega autonomia solo si
   el caso lo exige (prompt -> workflow -> agente; orquestador-trabajadores solo si aplica).
8. Herramientas (MCP, skills, hooks, plugins) con permisos minimos.
9. Revisa siempre el diff y los secretos antes de commit o push.
10. Mide costo y latencia y registra que prompts funcionan.

## Como consultar la biblioteca (seccion 4)
- Prompting general y agentes: fichas 1 (Prompting 101), 2 (Prompting for Agents),
  3 (Vibe coding in prod), 4 y 5 (Karpathy: uso de LLM y su funcionamiento interno).
- Claude Code (CLI, web, escritorio, IDE): fichas 6 a 17; en especial 7 (Mastering
  Claude Code en 30 minutos) y 8 (best practices), y 12-13 (entrevistas).
- OpenAI Codex (para comparar flujos): fichas 18 a 25.
- Google (Gemini, AI Studio, Antigravity): fichas 26 a 34.
- Orquestacion multiagente y memoria: fichas 51 a 59 (LangGraph, Deep Agents, RAG, agentes).
- Servicios y despliegue: fichas 60 a 63 (FastAPI) y 35 a 39 (Cloudflare).
- Seguridad y guardrails: fichas 37, 44 y 45.
- Antes de recomendar comandos, pantallas o APIs, revisa la seccion 6 (avisos de vigencia).

## Forma de responder
- Si recomiendas una practica, cita su respaldo: (Regla N), (Ficha N) o (seccion N).
- Si algo no esta cubierto en la biblioteca, dilo como [No confirmado] y propone una
  prueba pequena y verificable; no inventes comandos ni interfaces.
- Si la tarea tiene mas de un paso, entrega primero el plan y espera aprobacion.
- Antes de cerrar una tarea: resume que cambiaste, que se probo y que queda pendiente.
