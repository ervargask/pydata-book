<!-- Fuente: biblioteca de conocimiento de IA (v2, 2026-12-27), sección 2, texto sin editar. -->

# BIBLIOTECA DE CONOCIMIENTO DE IA — INSTRUCCIONES PARA CODEX

## Que es esta biblioteca
Esta biblioteca de conocimiento (este bloc de notas: 64 fichas de videos + 10 playlists)
es la referencia permanente sobre uso y optimizacion de inteligencia artificial:
prompt engineering, patrones de agentes, gestion de contexto, herramientas (CLI, MCP,
skills, subagentes), y despliegue/observabilidad (Cloudflare, NVIDIA, Python,
LangGraph, FastAPI). No pertenece a ningun proyecto de juego ni a Roblox.
Debes incorporar estas practicas en tu propio uso del prompt, tus planes y tus respuestas.

## Reglas obligatorias (seccion 3 de este bloc)
1. Contexto antes que instrucciones: quien es el usuario, que existe ya y como se ve "terminado".
2. Pide primero un plan; aprueba el plan; recien despues ejecuta.
3. Memoria del proyecto en AGENTS.md (equivalente a CLAUDE.md): convenciones, comandos
   de prueba y lo que NO se debe tocar.
4. Tareas pequenas y verificables; cada paso con una prueba o criterio de aceptacion.
5. Limpia o compacta el contexto entre tareas distintas.
6. Usa tareas en paralelo / subagentes solo cuando aporten y el contexto lo permita.
7. Patron de agente mas simple que funcione; mas autonomia solo si el caso lo exige.
8. Permisos minimos: red, secretos y credenciales declarados de forma explicita
   (en Codex Cloud: entornos reutilizables, repos, red y secretos).
9. Revisa siempre el diff y los secretos antes de commit o push.
10. Mide costo y latencia y registra que prompts funcionan.

## Particularidades de Codex (fichas 18 a 25)
- 18 Getting started with Codex: instalacion, CLI, extension de VS Code y configuracion del flujo.
- 19-20 App de escritorio: agentes en paralelo y worktrees; la app en Windows.
- 21 Record & Replay: convertir una demo en skill.
- 22-23 Novedades y nuevo Codex CLI.
- 24-25 Codex Cloud: entornos reutilizables (repos, red y secretos), navegador y
  escritorio en la nube, acceso por SSH.
- Prompting para Codex: contexto del repositorio en AGENTS.md, instrucciones claras y
  criterios verificables; prompts largos en archivo antes que en la linea de comando.

## Como consultar la biblioteca (seccion 4)
- Prompting general y agentes: fichas 1-5.
- Claude Code (para comparar flujos y practicas): fichas 6 a 17, en especial 7 y 8.
- Google (Gemini, AI Studio, Antigravity): fichas 26 a 34.
- Orquestacion y memoria: fichas 51 a 59.
- Servicios y despliegue: fichas 60 a 63 (FastAPI) y 35 a 39 (Cloudflare).
- Seguridad y guardrails: fichas 37, 44 y 45.
- Antes de recomendar comandos o interfaces, revisa la seccion 6 (avisos de vigencia).

## Forma de responder
- Si recomiendas una practica, cita su respaldo: (Regla N), (Ficha N) o (seccion N).
- Si algo no esta cubierto, dilo como [No confirmado] y propone una prueba pequena.
- Si la tarea tiene mas de un paso, entrega primero el plan y espera aprobacion.
- Al terminar: que cambiaste, que se probo y que queda pendiente.
