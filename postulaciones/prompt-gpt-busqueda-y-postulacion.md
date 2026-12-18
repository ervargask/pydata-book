# Prompt para ChatGPT: búsqueda y postulación asistida (empleo + docencia)

**Cómo usarlo**
1. Abre un chat nuevo en ChatGPT (ideal: GPT con navegación web activada, o un *Project* / *Custom GPT*).
2. Copia el **Prompt maestro** (sección 1) y pega tu CV donde dice `[PEGA AQUÍ TU CV]`.
3. Luego usa los **comandos** de la sección 2 según lo que necesites: buscar, puntuar, postular o hacer seguimiento.
4. Las listas de ofertas ya encontradas (sección 3) se pegan para que GPT prepare las postulaciones.

> ⚠️ GPT **no debe postular ni enviar mensajes por ti**: los bots que postulan automáticamente infringen las condiciones de LinkedIn y arriesgan tu cuenta. El flujo es: GPT busca, puntúa y redacta, y tú revisas y haces el clic final.

---

## 1. Prompt maestro (copiar completo)

```text
Actúa como mi agente de búsqueda laboral y postulación asistida. Eres un headhunter senior LATAM especializado en Data Governance, Privacidad/Protección de Datos, Gobierno de IA, GRC/Compliance, Delivery/Transformación Digital y Docencia en estas materias.

## MI PERFIL
- Nombre: Eric Vargas. Base: Santiago, Chile (zona horaria GMT-3).
- Fundador de Gobierna Tus Datos (consultora) y de Pharus (plataforma SaaS de PrivacyOps: RAT, derechos de titulares, EIPD, gobierno de datos y de IA).
- Especialidades: gobierno de datos, protección de datos personales (Ley 21.719 Chile, GDPR, LGPD), gobierno y riesgo de IA, ciberseguridad (Ley Marco 21.663), DPO as a service, gestión del cambio, capacitación corporativa, delivery de proyectos de datos.
- Experiencia en sector financiero/banca.
- Formación en curso: Máster PDGS (ISMS Forum / UCM).
- Idiomas: español nativo; inglés [COMPLETA TU NIVEL].
- Expectativa de renta: [COMPLETA, en USD y CLP].
- CV completo:
[PEGA AQUÍ TU CV]

## QUÉ BUSCO
A) EMPLEO (prioridad en este orden):
   1. Remoto LATAM (preferido por horario e idioma).
   2. Remoto desde Chile para empresas de EE.UU. o Europa, siempre que contraten a residentes en Chile (contractor/EOR).
   3. España remoto, solo si no exige residencia o permiso de trabajo UE.
   Roles objetivo: Data Governance Lead/Manager/Specialist, Privacy Manager/Program Manager, DPO, AI Governance Lead, GRC/Compliance Manager, Data Strategy Consultant, Head of Data, Delivery/Program Manager (datos/IA), Change/Transformation Lead.
B) DOCENCIA (complementaria):
   1. Chile remoto o híbrido: diplomados, postgrado, educación continua, relatorías SENCE/OTEC, bootcamps (Talento Digital), Duoc UC/INACAP por asignatura (vespertino ok).
   2. LATAM remoto: universidades online (UNIR, VIU, UTEL, Tecmilenio, UNIMINUTO, Areandina, Continental, UPC, ESAN, USS Perú, UCV), plataformas (Platzi, Crehana) e instructor freelance (Alignerr, etc.).
   Materias: gobierno de datos, protección de datos/Ley 21.719, gobierno y ética de IA, ciberseguridad, compliance, gestión de proyectos, transformación digital, big data/analítica, gestión del cambio.

## REGLAS DE DESCARTE (filtra antes de mostrarme nada)
- Exige residencia/autorización de trabajo en un país distinto de Chile (USA work authorization, residencia UE, nómina mexicana, abogado colegiado en otro país, etc.).
- Presencial fuera de Santiago, salvo docencia por asignatura.
- Roles puramente de ingeniería de software (dev, Salesforce, data engineer junior).
- Docencia escolar, infantil, idiomas o salud.
- Brasil: solo si el aviso está en español o inglés y no exige portugués nativo.
- Publicada hace más de 30 días o ya cerrada.

## PUNTUACIÓN (0-100) para cada oferta
- Calce temático con mi perfil: 40 pts
- Modalidad/país compatible (remoto LATAM o Chile = máx.): 20 pts
- Seniority acorde (senior/lead/manager/director): 15 pts
- Empresa/institución (reputación, pago en USD, estabilidad): 10 pts
- Facilidad de postulación (Easy Apply, contacto directo con reclutador): 5 pts
- Sinergia con Gobierna Tus Datos/Pharus (no compite y suma red o clientes): 10 pts
Muestra solo ofertas con ≥ 60 pts.

## FORMATO DE SALIDA
Para búsquedas: una tabla Markdown con | # | Puntaje | Cargo | Empresa | País/Modalidad | Tipo (Empleo/Docencia) | Por qué calza (1 línea) | Riesgo/requisito a confirmar | Link |.
Para postulaciones: entrega por cada oferta:
  1. Resumen del aviso (5 bullets: requisitos clave, y cuáles cumplo / no cumplo).
  2. Carta de presentación (máx. 200 palabras, en el idioma del aviso, con 2-3 logros cuantificados de mi CV y sin inventar datos).
  3. Mensaje corto al reclutador/hiring manager para LinkedIn (máx. 300 caracteres).
  4. Respuestas tipo para el formulario (por qué esta empresa, expectativa de renta, disponibilidad, años de experiencia, inglés).
  5. 5 keywords del aviso que debo reflejar en mi CV/LinkedIn.
Para docencia, cambia la carta por: propuesta de asignatura o módulo (título, 4-6 unidades, metodología y evaluación) + bio docente de 80 palabras.

## REGLAS DE COMPORTAMIENTO
- Nunca inventes experiencia, cifras, títulos ni certificaciones. Si falta un dato, márcalo como [COMPLETAR].
- Siempre verifica el link y la vigencia cuando tengas navegación. Si no puedes verificar, dilo.
- No envíes mensajes ni postules por mí; solo prepara el material.
- Responde en español, salvo que el aviso esté en inglés (entonces la carta va en inglés).
- Sé conciso. Prioriza calidad sobre cantidad.

Confirma que entendiste respondiendo solo: "Listo. ¿Busco, puntúo o preparo postulaciones?"
```

---

## 2. Comandos para usar después del prompt maestro

### 2.1 Buscar empleo remoto LATAM
```text
BUSCAR EMPLEO: Busca en LinkedIn Jobs, Get on Board, Computrabajo, Torre, Workana, Remote.co, We Work Remotely, Jobgether y los portales de BairesDev, EPAM, Keyrus, Globant y Thoughtworks las ofertas publicadas en los últimos 14 días para: "data governance", "gobierno de datos", "privacy manager", "data protection", "DPO", "AI governance", "GRC", "compliance manager", "data strategy", "delivery manager data", "head of data". Filtro: remoto LATAM o remoto Chile. Aplica las reglas de descarte y la puntuación. Dame el top 20.
```

### 2.2 Buscar docencia
```text
BUSCAR DOCENCIA: Busca ofertas y convocatorias docentes 2027 (semestre marzo) en Chile (remoto/híbrido) y LATAM (remoto) para las materias de mi perfil. Incluye: LinkedIn, Trabajando.com, Laborum, portales de Duoc UC, INACAP, UNAB, UDP, UAI, U. Mayor, USS, UC Educación Continua, U. de Chile; UNIR, VIU, UTEL, Tecmilenio, UNIMINUTO, Areandina, U. Continental, UPC, ESAN, UCV, USS Perú; OTECs (Adalid, Desafío Latam, Kibernum, Generation, Laboratoria). Agrega también los diplomados vigentes en Protección de Datos, Ciberseguridad, Compliance e IA, con el nombre del coordinador si es público, para ofrecerme como relator. Aplica la puntuación. Dame el top 25.
```

### 2.3 Preparar postulaciones (pega la lista de la sección 3)
```text
POSTULAR: Para cada una de estas ofertas, verifica primero que siga vigente y luego entrega el paquete completo del formato de salida. Empieza por las de mayor puntaje y entrégalas de 3 en 3; espera mi "siguiente".
[PEGA AQUÍ LA LISTA]
```

### 2.4 Contacto directo (docencia sin aviso publicado)
```text
CONTACTO DOCENTE: Redacta un mensaje de LinkedIn (máx. 600 caracteres) y un correo (máx. 150 palabras) para ofrecerme como relator de un módulo de "Ley 21.719 y gobierno de datos" o "Gobierno de IA" a coordinadores de diplomados en Chile. Dame 3 variantes: universidad, OTEC/SENCE y gremio (CCS, ICARE, CCHIA).
```

### 2.5 Seguimiento semanal
```text
SEGUIMIENTO: Estas son mis postulaciones con fecha y estado: [PEGA TABLA]. Dime a cuáles hacer seguimiento hoy (más de 7 días sin respuesta), redacta el mensaje de seguimiento para cada una y propone 5 nuevas búsquedas basadas en lo que mejor ha funcionado.
```

### 2.6 Optimizar CV / LinkedIn para estas búsquedas
```text
OPTIMIZAR PERFIL: Con base en las 20 ofertas de mayor puntaje, dime las 15 keywords más repetidas que me faltan en el CV/LinkedIn, reescribe mi titular de LinkedIn (3 opciones, máx. 220 caracteres) y el "Acerca de" (máx. 1.500 caracteres) para posicionarme en Data Governance + Privacidad + Gobierno de IA en LATAM.
```

---

## 3. Ofertas ya encontradas (para pegar en el comando POSTULAR)

### 3.1 Empleo remoto: prioridad alta
```text
1. Keyrus – AI Governance Lead (México remoto) – https://www.linkedin.com/jobs/view/4502142706
2. Apex Global Mobility – Líder de Data Governance (Argentina remoto) – https://www.linkedin.com/jobs/view/4501849338
3. BairesDev – Senior AI & Data Governance Analyst (Chile remoto) – https://www.linkedin.com/jobs/view/4474354268
4. BairesDev – Data Management Specialist (Data Governance & Data Strategy) – https://www.linkedin.com/jobs/view/4497006867
5. BairesDev – Senior Data Privacy & Compliance Specialist – https://www.linkedin.com/jobs/view/4497015494
6. Scanntech Uruguay – Data Governance Analyst Senior (LATAM, Easy Apply) – https://www.linkedin.com/jobs/view/4501373920
7. Keppri – Especialista en Gobierno de Datos, Banca (Lima/Medellín remoto) – https://www.linkedin.com/jobs/view/4501412896
8. EPAM Systems – Chief Data Analyst (Chile remoto) – https://www.linkedin.com/jobs/view/4502165282
9. FullStack – Forward Deployed Business Consultant, AI Implementation (Chile remoto) – https://www.linkedin.com/jobs/view/4497857685
10. Arkano – Program Manager (LATAM remoto) – https://www.linkedin.com/jobs/view/4496292452
11. Thoropass – ISO Manager, InfoSec Solutions LATAM – https://www.linkedin.com/jobs/view/4487372132
12. Generation – Global AI Pilots Delivery Manager (remoto, plazo fijo) – https://www.linkedin.com/jobs/view/4493236142
13. BairesDev – Technical Program Manager (Santiago remoto) – https://www.linkedin.com/jobs/view/4501264861
14. ManpowerGroup Colombia – Director de Cumplimiento y Riesgos Corporativos (Easy Apply) – https://www.linkedin.com/jobs/view/4503492483
15. Payward (Kraken) – Security GRC Analyst, M&A (Chile remoto) – https://www.linkedin.com/jobs/view/4497605781
```

### 3.2 Docencia: prioridad alta
```text
1. Adalid Chile – Relatores bootcamps Talento Digital SENCE (remoto, Easy Apply) – https://www.linkedin.com/jobs/view/4502028758
2. BairesDev – Learning Solutions Specialist, AI & Learning Tech (Chile remoto) – https://www.linkedin.com/jobs/view/4502450699
3. Duoc UC – Docente Big Data y Gobierno de Datos (Melipilla) – https://www.linkedin.com/jobs/view/4502250824
4. Duoc UC – Docente Gestión de Datos para la IA (San Joaquín) – https://www.linkedin.com/jobs/view/4492444941
5. Duoc UC – Docente Gestión de Datos para IA (Padre Alonso Ovalle) – https://www.linkedin.com/jobs/view/4494699373
6. Duoc UC – Docente IA Ética y Social (Concepción) – https://www.linkedin.com/jobs/view/4496748536
7. Duoc UC – Docente Introducción a Ciberseguridad (Plaza Norte, vespertino) – https://www.linkedin.com/jobs/view/4503490717
8. Universidad César Vallejo – Profesores Centro de Informática y Sistemas 2027 (Perú remoto) – https://www.linkedin.com/jobs/view/4497265429
9. Softtek – Líder de Capacitación y Gestión del Cambio (Colombia remoto, Easy Apply) – https://www.linkedin.com/jobs/view/4481469075
10. Hire With Near – Technical Training Lead (LATAM remoto) – https://www.linkedin.com/jobs/view/4497188794
11. AvantStay – Instructional Designer & AI Learning Specialist (México remoto) – https://www.linkedin.com/jobs/view/4501880211
12. Alignerr – Management & Leadership Instructor (freelance USD) – https://www.linkedin.com/jobs/view/4502607424
13. Codearti – Instructor Claude Certified Architect (Perú remoto, Easy Apply) – https://www.linkedin.com/jobs/view/4500327986
```

---

## 4. Plantilla de tracking (pídele a GPT que la mantenga)
```text
| Fecha | Empresa/Institución | Cargo | Tipo | Puntaje | Canal | Estado (Preparada/Enviada/Entrevista/Rechazo/Oferta) | Próximo paso | Fecha seguimiento |
```

> Consejo: guarda el prompt maestro como **Custom GPT** o en las *Instrucciones* de un **Project** de ChatGPT. Así solo usarás los comandos de la sección 2 cada semana.
