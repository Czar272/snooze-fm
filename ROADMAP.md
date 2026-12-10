---
proyecto: Snooze FM
estado: activo
alcance: definido
actualizado: 2026-12-10
---

# ROADMAP — Snooze FM

> **Meta (100 %):** el programa a dos voces suena solo cada mañana al apagar la alarma, sin desbloquear el teléfono, y se controla desde la app.

Cada hito es una fase del proyecto (H0 = Fase 0). Al terminar una tarea se marca aquí.

## H0 — Pruebas técnicas (hito: cada pieza riesgosa probada por separado)
- [x] Probar que Atajos baja el volumen de YouTube Music con "Leer texto", "Play Sound" y la automatización de alarma
- [x] Probar la automatización de alarma con el teléfono bloqueado → NO abre YouTube Music sin desbloquear (2026-12-07)
- [x] Probar "Play Sound" con el teléfono bloqueado → funciona (2026-12-07)
- [x] Probar "Play/Pause" con el teléfono bloqueado cuando YouTube Music fue la última app en sonar → funciona (2026-12-07)
- [x] Iniciar sesión con `garminconnect` y leer pasos, calorías, ejercicio y sueño (2026-12-07; tokens en ~/.garminconnect)
- [ ] Medir cuánto tarda el sueño en aparecer en Garmin tras despertar (`scripts/medir_sueno.py`): estimación del export: mediana ~50 min y 41 % de noches sin sincronizar ese día (2026-12-08); falta medir en vivo abriendo Garmin Connect al despertar
- [x] Autenticar `ytmusicapi` y leer la playlist "Wake Up" (2026-12-07; cookies en secrets/, la lectura no las necesita)
- [x] Crear la playlist "Wake Up" en YouTube Music con el banco de canciones (ya existía: 500 canciones)
- [x] Crear proyecto de Google Cloud, activar Text-to-Speech, alerta de presupuesto de $1 y elegir la voz en-US de Chirp 3 HD (2026-12-07; 6 voces al azar, ver config.yaml)
- [x] Crear cuenta en la Console de Anthropic y recargar saldo mínimo (2026-12-08; espacio de trabajo "Snooze FM", local vía `ant auth login`)
- [x] Crear bucket en Google Cloud Storage (us-central1) con acceso por rutas no adivinables (2026-12-08; nombre y carpeta secreta en .env: AUDIO_BUCKET, AUDIO_PREFIX)
- [x] Medir cuánto tarda en arrancar una GitHub Action disparada desde Atajos (workflow_dispatch) (2026-12-08: 8–13 s desde que GitHub recibe el disparo hasta Python + dependencias listos; ~2 s de cola)

## H1 — El despertador funciona (hito: una mañana completa sonando sola al apagar la alarma)
- [x] Estructura del proyecto en Python y secretos en GitHub
- [x] Colector Garmin: pasos, calorías, ejercicio de ayer y sueño de anoche (2026-12-08; `snooze/colector_garmin.py`, ver con `scripts/ver_garmin.py`)
- [x] Colector de clima (Open-Meteo) (2026-12-08; `snooze/colector_clima.py`, Ciudad de Guatemala, bloques mañana/tarde/noche)
- [x] Colector de calendario (enlace público de iCloud, guardado como secreto): hoy y semana (2026-12-08; `snooze/colector_calendario.py`, calendarios Home y Work, aún sin eventos)
- [x] Colector "On this day" (Wikipedia) y palabra del día (2026-12-08; `snooze/colector_efemerides.py`, `snooze/colector_palabra.py` con Merriam-Webster)
- [x] Elección de canción de la playlist "Wake Up" según datos (2026-12-08; `snooze/cancion.py`: el código filtra y pasa 8 candidatas, el guion elige)
- [x] Memoria anti-repetición (canciones, chistes, datos, palabras) en JSON (2026-12-08; `snooze/memoria.py`, en el bucket privado)
- [x] Prompt de locutora: tono radio matutina, humor, cuentas útiles, entrada a la canción (2026-12-08; `prompts/locutora.md` + `snooze/guion.py`, vista previa con `scripts/ver_guion.py --audio`; falta ajustar con la opinión de Cesar)
- [x] Ediciones especiales de lunes y domingo (2026-12-08; Monday Recap con marcador por meta y mejor día; Sunday Edition con lo que aún se puede cerrar y la agenda de la semana siguiente)
- [x] Generación de voz con Google TTS y respaldo si falla (2026-12-08; `snooze/programa.py`: voz del día → Zephyr; si falla Claude, parte A corta de respaldo)
- [x] ~~Música de fondo libre de derechos bajo la voz (a prueba)~~ descartada (2026-12-08): solo voz; la música entra al final con la canción
- [x] Action nocturna: parte A → Cloud Storage (2026-12-08; `.github/workflows/parte_a.yml`, 2:17 y 3:47 Guatemala; probada en Actions: 34 s)
- [x] Action de la mañana (workflow_dispatch): parte B → Cloud Storage (2026-12-08; `.github/workflows/parte_b.yml`; parte B lista ~32 s después del disparo)
- [x] Atajo: disparar parte B, reproducir A, esperar/reproducir B, luego la canción (2026-12-08; atajo "Snooze FM" probado en el iPhone de punta a punta)
- [x] Mensaje de respaldo si el sueño aún no está sincronizado (2026-12-08; la locutora lo dice y sugiere abrir Garmin Connect; sin Claude, `respaldo_parte_b`)
- [x] ~~Prueba de una semana completa~~ no se hará como fase aparte (2026-12-08, decisión de Cesar): se sigue desarrollando y los errores se resuelven sobre la marcha

## H2 — Motivación inteligente (hito: el programa te habla de tus metas y progreso)
- [x] Definir metas y crear `metas.yaml` (leer de Garmin Connect las que existan) (2026-12-07)
- [x] Meta semanal de calorías con cuentas de "cómo vas" y "cómo repartir lo que falta" (2026-12-08; `resumir_semana`: total, faltan y por día restante)
- [x] Ejercicio según el clima: mejor hora para moverse afuera (temperatura, lluvia, UV, luz) que no choca con el calendario, más una alternativa; bajo techo si llueve todo el día
- [x] Estrés y Body Battery: estrés de ayer contra la semana, minutos de estrés alto, Body Battery mínima y el veredicto de Garmin; Body Battery al despertar en la parte B
- [x] Rachas: pasos (2026-12-08, ventana de 60 días) y sueño (2026-12-09, noches seguidas durmiendo lo necesario, hasta 21 hacia atrás)
- [x] Calificar la canción y usarlo en la elección (desde la app, con 4 niveles de peso)
- [x] Feed de podcast privado: episodio por día (A + B + cierre) y feed RSS en la carpeta secreta; enlace en Studio

## H3 — Radio de verdad (hito: la canción entra debajo de la voz sin corte)
- [x] Dividir el audio en "programa" y "salida" (~10 s) (2026-12-08; probado en el iPhone: la salida = las 2 últimas frases de la parte B, ~8 s, suena encima de la canción con ducking)
- [x] Atajo: programa → abrir la canción → salida con ducking (la canción entra a mitad del sueño)
- [x] La canción entra a mitad del reporte de sueño (Claude marca la línea; desde ahí va en la salida, encima de la música) y voces normalizadas al mismo volumen (2026-12-10)
- [x] Precarga nocturna (servidor): canción de mañana elegida a las 10 p.m. (manana.json), POST /api/precarga y "precargada" en hoy.json (2026-12-10)
- [ ] Precarga nocturna (iPhone): automatización "al conectar el cargador" y Play en el atajo de la alarma
- [ ] Atajo: acción Pausar al inicio (iOS reanuda la última app de audio al apagar la alarma)

## H4 — Centro de control: app "Snooze FM" en el iPhone (hito: ver, escuchar y ajustar el programa desde el teléfono)
Nombre de la app en el teléfono: "Snooze FM"; entre nosotros, "el centro de control". Arquitectura: PWA + API en Cloud Run (ver CONTEXT.md). Diseño de referencia: prototipo en Figma Make.
- [x] Decidir arquitectura (cómo habla la app con el sistema) y estilo visual (referencias)
- [x] Base del repo: `pyproject.toml` + `uv.lock`, CI (ruff + pytest), Dependabot, ramas + PR
- [x] Endurecer el backend: orden de escritura de la parte A, B sin A de hoy, memoria con bloqueo y versiones, fallos que avisan, modo ensayo, votos con marca de tiempo, voz de B = voz de A, cierre como campo, errores bien atribuidos, tokens de Garmin con precondición
- [x] Ampliar la ficha del día (por qué de la canción, conclusión del sueño, consejo, fuentes, versión, duración de la canción) y recalcular los días anteriores con datos definitivos
- [x] Lógica de los scripts movida a `snooze/flujos.py` para que la API la reutilice
- [x] API en Cloud Run (solo lectura primero) + despliegue automático
- [x] Hoy (con la agenda): lo que dijo el programa y lo que no (por qué la canción, conclusión del sueño, consejo, dato curioso con fuente, palabra con enlace), dato curioso extra de la app si existe, y los audios para volver a escucharlos
- [x] Calificar la canción desde la app: 👍 me gusta, 👎 no me gusta, ⭐ favorita (backend con tres niveles listo: `calificar.py`/memoria)
- [x] Notificación al terminar la canción para calificarla (Web Push: se activa en Studio; la manda el workflow de la B al terminar la canción; tocarla abre los votos)
- [x] Reproductor expandido al estilo Apple Music: tarjetas sincronizadas con lo que dice la locutora (guion por secciones + audio por sección), capítulos y ±15 s
- [x] Votos animados de 4 niveles (❤️ ×2, 👍 ×1.5, sin voto, 👎) y portada real de la canción
- [x] Historial de 90 días: fichas y audios de cada día; canciones sonadas con su calificación (y poder cambiarla)
- [x] Regenerar el programa de hoy desde la app (botón Rebuild → workflow rehacer)
- [x] Disparo confiable de la parte A: Cloud Scheduler 2:15 + cron de GitHub de respaldo; si aun así no hay A, la B la genera en la mañana y la incluye en su audio
- [x] Progreso: semana con gráficas (pasos, calorías, ejercicio, intensidad, sueño), racha y semanas pasadas
- [x] Editar las metas desde la app (`ajustes.json` en el bucket)
- [x] Preferencias con alcance "solo mañana" / "para siempre": voz, temas (como tendencia, no restricción) y pedido de canción (artista, canción o mood)
  - [x] Backend: `preferencias.py`, `GET/PUT /api/preferencias`, voz en el audio, temas y pedido en el guion, búsqueda en YouTube Music si la playlist no tiene lo pedido
  - [x] Pantalla en la app: alcance Just tomorrow / Always, voz, temas con sugerencias, pedido de canción y resumen del próximo programa
  - [x] Muestras de voz: ▶ junto a cada voz (`scripts/muestras_app.py` las genera en muestras/)
- [x] Estado del sistema (Studio): cómo salió el programa de hoy (hora, quién lo lanzó, cuánto tardó, sueño sincronizado), avisos (Garmin, playlist, guion de respaldo, fuentes caídas, corridas con avisos), costo estimado del día y del mes, corridas recientes, sesión de Garmin y botón Rebuild

## H5 — El show (hito: un programa con dos locutores)
- [x] Investigar voces multi-hablante (Google) y costo: Gemini TTS ~$3/mes vs. Chirp 3 HD línea por línea, gratis → Chirp 3 HD
- [x] Guion en formato diálogo (se turnan los temas, pase por nombre, humor pesado)
- [x] Mezcla de dos voces y prueba (ensayo en Actions: B en 14 s)
- [x] Voz del co-locutor en Preferences (8 voces con muestra; Off = programa a una voz)
- [x] Actitud (Roast me, Motivate me, Be kind, Keep it chill, Chaos mode) e intensidad del humor (1 Clean … 5 No filter, 6 After Dark 18+) en Preferences, con chistes de muestra por nivel
- [x] Elegir la voz del co-locutor por defecto: Cesar la elige en Preferences › Always (2026-12-09: Algieba)

## Fuera del alcance
- App nativa para el iPhone con Capacitor (cuando Cesar tenga su Mac).
- Integración con el tablero de proyectos: leer avances y deadlines y mencionarlos en el programa (antes Fase 6).
- Abrir el proyecto a otras personas (español/inglés, conectar servicios, confirmación de edad para After Dark).
- Jingle propio de la estación.

## Radar
- **Tecnologías:** Google Cloud TTS (Chirp 3 HD, Gemini TTS multi-hablante), API de Claude, Atajos de iOS y AlarmKit, Web Push en iOS, Cloud Run y Cloud Scheduler.
- **Competencia:** resúmenes matutinos con IA (Gemini, Apple Intelligence, Alexa), Spotify DJ, apps de despertador con briefing hablado.
- **Datos:** cambios en Garmin Connect (librería no oficial `garminconnect`), YouTube Music (`ytmusicapi`, no oficial), Open-Meteo, Wikipedia "On this day".
- **Guatemala y regulación:** clima de Ciudad de Guatemala; sin regulación aplicable por ser de uso personal.
