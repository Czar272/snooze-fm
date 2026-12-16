# Ideas, extensiones y alternativas — snooze-fm

## Extensiones a futuro
- Integración con el tablero de proyectos (avances, deadlines) → Fase 6.
- App "bitácora" → adoptada como Fase 4, el centro de control (2026-12-08).
- Dos locutores en conversación → Fase 5.
- **App "bitácora" del programa** (idea de Cesar, 2026-12-08): una web app instalable en el iPhone (PWA, se agrega a la pantalla de inicio; sin cuenta de Apple ni App Store) para ver todo el día lo que dijo el programa y más:
  - Por día: pasos/calorías/metas de ayer, conclusión del sueño, el consejo, la canción con el porqué de la elección, el dato curioso (de la canción o de "On this day") con enlace a Wikipedia u otra fuente, la palabra del día, y los audios para volver a escucharlos.
  - Historial de días anteriores y resumen semanal (cómo fue la semana vs metas).
  - Más adelante: preferencias de música (un tipo, una canción o un artista para mañana), enviadas por un atajo o un formulario que dispare una Action.
  - Cómo: cada programa guarda una "ficha" JSON del día (datos + análisis + extras que el guion no dijo) en el bucket privado; una página estática bajo la ruta secreta del bucket público la muestra. Claude puede escribir los extras en la misma llamada del guion (campos adicionales del esquema), con poco costo extra.
  - Datos de canciones con fuente: buscar la canción/artista en Wikipedia y pasarle a la locutora ese texto con su enlace; así puede dar datos curiosos verificables sin inventar.
  - Paso barato desde ya: guardar la ficha diaria desde la primera Action, para que el historial exista cuando se haga la app.
  - Calificar la canción desde la app con tres niveles (👍 me gusta, 👎 no me gusta, ⭐ favorita) y una notificación al terminar la canción para calificarla (idea de Cesar, 2026-12-08; reemplaza al atajo 👍/👎, que no se armó). La Action `calificar.yml` ya existe y se reutiliza.
  - Elegir la voz de la locutora desde la app (idea de Cesar, 2026-12-08): "solo para mañana" o "para siempre", en vez de la voz al azar del día.
  - Preferencias de temas (idea de Cesar, 2026-12-08): elegir temas para el dato del día, la palabra o las notas (películas, tech, filosofía, Marvel, etc.), opcional, con alcance "solo para mañana" o "para siempre". El guion los usaría para elegir la efeméride o el ángulo, y para el ejemplo de la palabra.
- Alarmas dentro de una app propia (AlarmKit, iOS 26+): solo si algún día se paga la cuenta de desarrollador de Apple ($99/año) y la app deja de caducar cada 7 días. Ventaja: saber la hora exacta de la alarma y pregenerar la parte B.

- Si se abre a otras personas: el nivel 6 "After Dark" necesita confirmación de mayoría de edad y de que todo es ficción (hoy no la tiene porque solo lo usa Cesar).
- **Abrirlo a otras personas** (Cesar, 2026-12-08): cuando toda la funcionalidad personal esté lista. Requiere una forma fácil de conectar cada servicio (correo, streaming de música, metas de ejercicio y de dónde salen, calendario, etc.) y poder alternar el idioma del programa y de la app (español/inglés; hoy todo es inglés por costo: las fuentes y la palabra del día son en inglés).

- **App nativa para el iPhone** (Cesar, 2026-12-08): cuando la web app esté terminada, empaquetarla con Capacitor (misma app React, sin reescribir). Plan: primero **gratis con su Apple ID**, compilando e instalando desde una Mac prestada (compañeros de trabajo o una amiga); caduca cada 7 días y hay que reinstalarla. La cuenta de desarrollador (US$99/año: dura un año, builds en Mac en la nube, AlarmKit, notificaciones nativas, widgets) solo si el proyecto se abre al público y genera ingresos.

- Reproductor expandido (la pantalla al tocar la barra flotante: portada, barra de avance y los datos que va mencionando el show) que reproduzca la secuencia completa como la mañana nativa: A → B → canción de Apple Music → salida con la música bajada. En la app Capacitor con el reproductor nativo si se puede; si no, en la migración a SwiftUI (pedido 2026-12-16).

## Ideas parecidas / variantes
- Jingle propio de la estación ("You're listening to Snooze FM!").
- Voz distinta por día de la semana → adoptada como voz al azar diaria (config.yaml, 2026-12-07).
- Cada voz como "personaje" de la estación con nombre y estilo propio.

## Alternativas de enfoque descartadas (y por qué)
- Edición de buenas noches: el usuario no la usaría.
- Enviar el audio por Telegram: no le gustó; se pierde el arranque automático con la alarma.
- Suscripción athletedata: no quiere pagar suscripción.
- ElevenLabs ($6/mes): las voces Chirp 3 HD de Google gustaron y son gratis.
- Conexión de Claude con Apple Salud: solo disponible en EE. UU. y no trae estrés/Body Battery.
- Descargar audio de YouTube para mezclarlo: viola condiciones de YouTube.
- Cloudflare R2 para los audios: cambiado a Google Cloud Storage (2026-12-08) para no abrir otra cuenta; R2 solo convendría si el volumen de descargas creciera mucho.
- Música de fondo bajo la voz: descartada el 2026-12-08, el usuario prefiere solo voz y la canción al final.
- Parte B en función serverless (Vercel/Cloud Run): descartada el 2026-12-08, Actions arranca en ~10–15 s.

## Mejoras pendientes de evaluar
- ~~Analizar estrés/Body Battery~~ → hecho en la Fase 2 (2026-12-09).
