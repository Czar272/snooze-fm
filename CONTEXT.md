# snooze-fm
> Radio despertador personal: al apagar la alarma del iPhone, una locutora en inglés te da tu resumen matutino (sueño, metas, agenda, clima, dato curioso) y te deja con una canción de tu playlist.

Tipo: software (proyecto personal) · Creado: 2026-12-07 · Estado: idea definida

## Problema y porqué
Estar al tanto de las metas físicas (ejercicio, pasos, calorías) sin tener que abrir apps, y empezar el día con ánimo: feliz, riéndose un poco y con un dato curioso para pensar o investigar más.

## Usuario / cliente
Uso personal: Cesar, iPhone 16 Pro Max, Garmin Forerunner 165, YouTube Music, en Guatemala.

## Propuesta de valor (qué lo hace distinto)
No lee números: los interpreta como una locutora de radio matutina que te conoce. Ejemplo: "te faltan 6,800 calorías para las 21k de la semana; repártelas en ~1,700 diarias o métele un día doble". Tono alegre, con humor, con entrada de radio a la canción (juego de palabras con título/coro/artista, de vez en cuando un dato curioso corto).

## Éxito: cómo se mide
- (propuesta técnica) Se escucha casi todas las mañanas sin saltarlo.
- (propuesta técnica) Ayuda a cumplir la meta semanal de calorías/ejercicio.

## Metas · No-metas · Anti-metas
- Metas: resumen diario hablado de ~2 min en inglés; datos de Garmin interpretados frente a metas; canción elegida según los datos; efecto de radio (la canción entra mientras la locutora aún habla).
- No-metas: edición de buenas noches; envío por Telegram.
- Anti-metas (propuesta técnica): que se vuelva repetitivo; que dé números equivocados; que requiera mantenimiento constante; que la alarma deje de sonar por depender de la app.

## Alcance de la primera versión
Programa diario en dos partes:
- **Parte A (generada a medianoche):** saludo, clima, calendario (hoy / semana los lunes), efeméride ("On this day"), palabra del día en inglés, dato curioso, elección de canción, cierre/presentación.
- **Parte B (generada al apagar la alarma):** sueño de anoche (aún no existe a medianoche), pasos/calorías/ejercicio de ayer frente a metas.
- Canción de una sola playlist "Wake Up" en YouTube Music, elegida por Claude según los datos.
- Memoria para no repetir canciones, chistes, datos y palabras.
- Ediciones especiales de lunes (semana que empieza) y domingo (cierre de semana).
- Música de fondo libre de derechos bajo la voz (a prueba; se quita si no gusta).

## Enfoque elegido (y alternativas descartadas con su razón)
**Elegido — Opción A: todo en GitHub Actions + Atajos de iOS.**
- Action nocturna (cron) genera la parte A; la parte B se dispara desde el atajo de la alarma (workflow_dispatch) y se genera mientras suena la A.
- Datos: `garminconnect` (no oficial), Open-Meteo, Wikipedia "On this day", calendario por dirección secreta iCal (Google) o calendario público de iCloud.
- Guion: API de Claude (Sonnet). Voz: Google Cloud TTS Chirp 3 HD, voz en-US, gratis (primer millón de caracteres/mes).
- Música: `ytmusicapi` (no oficial) lee/edita la playlist "Wake Up".
- Audios y feed de podcast en Google Cloud Storage (bucket en us-central1, mismo proyecto que la voz; gratis, rutas no adivinables). Memoria anti-repetición en JSON en el bucket privado (`memoria/memoria.json`).
- Efecto radio con Atajos: abrir URL de la canción → pausar → Play Sound (programa) → reanudar canción → Play Sound (salida de ~10 s). iOS baja la música mientras habla y la sube sola (probado el 2026-12-07).

**Descartadas / aplazadas:**
- Opción B (parte B en función serverless): solo si la parte B no llega a tiempo con Actions.
- ElevenLabs ($6/mes): las voces de Google gustaron.
- App nativa iOS como requisito del efecto radio: ya no hace falta gracias a Atajos.
- Alarmas dentro de una app propia (AlarmKit): app instalada gratis caduca cada 7 días → riesgo de que no suene la alarma.
- Descargar audio de YouTube para mezclarlo: viola condiciones de YouTube.

## Modelo de negocio (si aplica)
No aplica. Presupuesto: ~$0.40/mes (solo API de Claude). Tope aceptado: $10/mes.

## Referentes y competencia
Programas matutinos de radio (tono y entradas a canciones). Resúmenes de Garmin Connect / athletedata (descartado por ser suscripción).

## Restricciones y riesgos
- `garminconnect` y `ytmusicapi` son no oficiales: pueden romperse si Garmin/Google cambian algo.
- El refresh token de Garmin ROTA en cada renovación (probado 2026-12-08): no puede vivir en un secreto fijo de GitHub; hay que guardarlo donde las Actions puedan reescribirlo. Las corridas locales y las de Actions deben compartir el mismo almacén, o una invalidará a la otra.
- El sueño se cierra al despertar y tarda en sincronizar: puede no estar listo para la parte B.
- GitHub Actions: medido el 2026-12-08 (5 runs, 3 desde el atajo del iPhone): ~2 s de cola + 8–13 s hasta tener Python y dependencias listos. Falta una muestra a la hora real de la alarma.
- Abrir URLs/apps desde una automatización con el teléfono bloqueado pide desbloqueo (probado 2026-12-07; iOS no tiene ajuste para saltarlo). Solución: el atajo empieza con lo que funciona bloqueado (disparar parte B y reproducir parte A) y abre YouTube Music después, cuando ya se desbloqueó con Face ID. "Play Sound" y "Play/Pause" sí funcionan bloqueado (probado 2026-12-07), lo que permite una mejora futura: precargar la canción la noche anterior.
- Credenciales siempre como secretos de GitHub, nunca en el repo. Los audios contienen datos personales (sueño, metas): rutas no adivinables.
- Usuario trabaja en Windows con PowerShell (sin WSL ni Mac).

## Decisiones tomadas (fecha · decisión · razón · quién)
- 2026-12-07 · Opción B (proyecto propio) en vez de suscripción athletedata · no pagar suscripción · usuario
- 2026-12-07 · Tono alegre con humor, foco en metas físicas y ánimo · objetivo del proyecto · usuario
- 2026-12-07 · Metas: de Garmin Connect si existen; si no, `metas.yaml` · Garmin no tiene meta semanal de calorías · propuesta técnica, aceptada
- 2026-12-07 · Guion con API de Claude · presupuesto < $10/mes · usuario
- 2026-12-07 · Voz Google Chirp 3 HD (gratis) en vez de ElevenLabs · le gustaron las voces · usuario
- 2026-12-07 · Programa en inglés, ~2 min · preferencia · usuario
- 2026-12-07 · La canción entra en los últimos ~10 s mientras la locutora habla · evitar el corte que rompe el mood · usuario
- 2026-12-07 · Presentación de canción: juego de palabras; dato curioso corto de vez en cuando (propuesta: 1–2 por semana, solo datos seguros) · usuario
- 2026-12-07 · Una sola playlist "Wake Up"; Claude elige según datos · usuario
- 2026-12-07 · Arquitectura opción A (todo en GitHub Actions, programa en dos partes) · simple y gratis · propuesta técnica, aceptada
- 2026-12-07 · Calendario incluido desde fase 1 · usuario
- 2026-12-07 · Efecto radio con Atajos (ducking probado y funciona) · gratis, sin app · usuario
- 2026-12-07 · Alarma del iPhone, no alarmas en app propia · fiabilidad · propuesta técnica, aceptada
- 2026-12-07 · Nombre: snooze-fm · usuario
- 2026-12-07 · Desbloquear el teléfono al apagar la alarma es aceptable; el atajo se ordena para que lo que necesita desbloqueo vaya después de la parte A · usuario
- 2026-12-07 · Metas propias en `metas.yaml`: 10,000 pasos/día fijos (no la meta automática de Garmin), 21,000 kcal totales/semana, 4 días de ejercicio/semana; minutos de intensidad se leen de Garmin (150/semana) · Garmin solo expone pasos (automática), intensidad, pisos e hidratación · usuario
- 2026-12-07 · Semana de lunes a domingo para metas semanales · coincide con ediciones de lunes/domingo · propuesta técnica
- 2026-12-07 · `garminconnect` >=0.3.22,<0.4: tokens propios en `~/.garminconnect/garmin_tokens.json`; en Actions irán como JSON en el secreto `GARMINTOKENS` · la 0.3 dejó garth · técnico
- 2026-12-07 · Si Garmin no tiene datos (reloj descargado o sin sincronizar) los campos llegan `null`, no 0: el programa debe decirlo y no reportar "0 pasos" · visto en pruebas · técnico
- 2026-12-07 · Meta de sueño = "sleep need" de Garmin (se lee cada día; hoy 8 h) · usuario
- 2026-12-07 · `ytmusicapi` con autenticación de navegador (cookies en `secrets/ytmusic_browser.json`; en Actions, secreto `YTMUSIC_AUTH`), no OAuth · el OAuth de ytmusicapi falla desde 2025 (issues #813, #921) · técnico
- 2026-12-07 · La playlist "Wake up" es pública (500 canciones, 272 artistas; soul/funk, rock en español, disco/house): el programa la lee SIN autenticación; las cookies solo se usarán para modificarla (👍/👎, Fase 2) · menos piezas que caducan · propuesta técnica
- 2026-12-07 · ~60 canciones duran más de 6 min (mezclas extendidas, máx. 14:36): no se excluyen; el programa termina al entrar la canción · técnico
- 2026-12-07 · Voz: cada día una al azar entre Achernar, Aoede, Callirrhoe, Despina, Sulafat y Zephyr (Chirp 3 HD en-US), con la fecha como semilla y sin repetir la de ayer; respaldo Zephyr · variedad sin perder consistencia entre partes A y B · usuario
- 2026-12-08 · API de Claude en un espacio de trabajo propio "Snooze FM" con tope de gasto; en el PC se autentica con el CLI `ant` (`ant auth login`, sin llave en .env); GitHub Actions usará una API key aparte (`snooze-fm-actions`) como secreto · aislar gasto y poder revocar cada acceso por separado · usuario
- 2026-12-08 · Google Cloud Storage en vez de Cloudflare R2 para audios y feed · reusa el proyecto y la facturación de Google Cloud de la voz (una cuenta y credencial menos); la ventaja de R2 (salida de datos gratis) no pesa con ~3 MB/día · usuario
- 2026-12-08 · Configuración del bucket: región us-central1 (capa gratis), lectura pública solo con `roles/storage.legacyObjectReader` (leer sin listar), audios subidos con `Cache-Control: no-store` · que las rutas no adivinables no se puedan listar y que la parte B nunca llegue vieja por caché · técnico
- 2026-12-08 · Bucket creado con gcloud: nombre con sufijo aleatorio y audios bajo una carpeta aleatoria de 32 caracteres (ambos solo en .env / secretos), sin soft delete (no ocupar espacio facturable), borrado automático a los 90 días (no guardar datos personales indefinidamente). Probado: ruta exacta 200 con `no-store`, listar 403, ruta inventada 404 · privacidad y capa gratis · técnico
- 2026-12-08 · La parte B se queda en GitHub Actions (no hace falta función serverless) · arranca en ~10–15 s y la parte A dura ~2 min, margen de sobra · técnico
- 2026-12-08 · El atajo dispara la Action con un token fine-grained (`snooze-fm-atajo`) limitado a este repo y a Actions: Read and write · permiso mínimo; ojo con su fecha de vencimiento · usuario
- 2026-12-08 · Tokens de Garmin en un bucket privado de Cloud Storage (acceso público bloqueado); `snooze/garmin.py` los baja, y los vuelve a subir cuando rotan. Local y Actions usan el mismo archivo. Rotación probada: se renueva, se sube y una sesión nueva funciona · el refresh token rota · usuario
- 2026-12-08 · Actions entra a Google por Workload Identity Federation (sin llaves): cuenta de servicio `snooze-fm-actions` con objectAdmin solo en los dos buckets; el proveedor solo acepta el repo Czar272/snooze-fm. La voz en Actions usa esa identidad (sin API key de TTS en GitHub) · ninguna credencial de Google guardada ni que caduque · técnico
- 2026-12-08 · Secretos en GitHub: AUDIO_BUCKET, AUDIO_PREFIX, PRIVATE_BUCKET, ANTHROPIC_API_KEY; variables: GCP_WIF_PROVIDER, GCP_SERVICE_ACCOUNT · técnico
- 2026-12-08 · Voz del día sin estado: bloques de 6 días en orden aleatorio determinista (semilla = número de bloque); cada voz suena una vez por bloque y nunca repite la del día anterior · partes A y B coinciden sin guardar nada · técnico
- 2026-12-08 · La Claude Console muestra saldo de USD 100 en la organización: el crédito del plan Max sí cubre la API. Llave `snooze-fm-actions` creada y probada desde Actions (listar modelos → 200) · usuario
- 2026-12-08 · Alarma entre semana de 5:00 a 7:00, fines de semana desde las 6:00; clima de Ciudad de Guatemala (America/Guatemala, UTC-6) · el cron de la parte A debe dejarla lista antes de las 5:00 con margen para los retrasos del cron de Actions (que puede atrasarse o saltarse en horas pico) · usuario
- 2026-12-08 · Colector Garmin: las cuentas (total semanal, cuánto falta, cuánto toca por día de hoy al domingo) se hacen en Python, no en el modelo; minutos de intensidad = moderados + 2×vigorosos de las estadísticas diarias; "día de ejercicio" = cualquier actividad registrada (caminar incluido); el lunes la semana anterior se da por cerrada (resumen) · el modelo se equivoca con números; regla de Garmin; coincide con metas.yaml · técnico
- 2026-12-08 · Clima: pronóstico del día en bloques mañana/tarde/noche; la lluvia se decide por probabilidad (≥ 40 %) y el cielo por el código más frecuente del bloque, no por el código diario de Open-Meteo (que es el peor del día: daba "drizzle" con 2 % de lluvia) · evitar avisos falsos · técnico
- 2026-12-08 · Calendario: iCloud (no Google) con el enlace de "calendario público" de cada calendario, guardado como secreto; no se cambia la forma de organizarse · el usuario tiene varias cuentas de Google (trabajo, universidad) y centraliza en iCloud; el enlace es de solo lectura y si se filtra solo expone ese calendario (una contraseña de app de iCloud daría acceso a correo y contactos) · usuario
- 2026-12-08 · "On this day": todos los eventos *selected* de Wikipedia en inglés, sin descartar ninguno; el guion elige cuál contar y con qué tono · usuario (se quitó el filtro de efemérides sombrías que se había propuesto)
- 2026-12-08 · Palabra del día: RSS de Merriam-Webster (palabra, pronunciación, definición corta, ejemplo, origen) en vez de Wiktionary · llega limpia; Wiktionary viene en marcado wiki difícil de limpiar · técnico
- 2026-12-08 · Playlist "Wake up" recreada por el usuario (95 canciones, pública); se identifica por ID en config.yaml (`musica.playlist_id`), no por nombre · al recrearla con el mismo nombre cambia el ID; leer por ID no necesita login · usuario
- 2026-12-08 · Canción: el código descarta las no disponibles, las que sonaron en la ventana (la mitad de la playlist en días, máx. 60) y los artistas de los últimos 3 días; baraja con la fecha como semilla y pasa 8 candidatas al guion, que elige según el día; si el guion falla, la primera · reglas duras en código, criterio de ánimo en el modelo · técnico
- 2026-12-08 · La canción se elige en la parte A (de noche), no en la B · la parte B queda corta y rápida, y deja abierta la precarga nocturna de la canción (IDEAS) · técnico
- 2026-12-08 · Memoria anti-repetición en el bucket privado (`memoria/memoria.json`), no en el repo; se poda a 400 días · las Actions la escriben cada noche y mañana: en el repo generaría commits diarios que chocan con nuestros cambios · técnico (cambia la decisión inicial de guardarla en el repo)
- 2026-12-08 · Calendario: calendarios Home y Work (en ese orden en ICAL_URLS); se expanden eventos repetidos, se ignoran los cancelados y solo se pasan título, hora, lugar y calendario (nunca notas); hoy + próximos días hasta el domingo (el domingo, la semana siguiente); si un calendario falla se sigue con los demás sin mostrar su URL · técnico
- 2026-12-08 · Guion con Claude Sonnet 5.5 (`claude-sonnet-5-5`, esfuerzo medium, en config.yaml); instrucciones en inglés en `prompts/locutora.md`; respuesta con esquema JSON fijo (texto + canción elegida + chistes/efeméride/dato usados, para la memoria); respaldo automático de la API a otro modelo si un clasificador rechaza la petición · costo medido ~US$0.04 por programa (~US$1.2/mes) · usuario (Sonnet)
- 2026-12-08 · Reparto del programa: parte A (noche) = saludo, clima, calendario, ayer y semana vs metas, On this day, palabra del día y elección de canción; parte B (mañana) = sueño, enlace con el plan del día y presentación de la canción, recibiendo la parte A para no repetirse. Largo objetivo: A 190–230 palabras (~1.5 min), B 70–110 (~40 s) · la parte A debe cubrir lo que tarda en generarse la B · técnico
- 2026-12-08 · Dato curioso sobre canción/artista: máximo 2 por semana, en días al azar (~30 %), y solo si es famoso y seguro; si no, juego de palabras. Chistes de los últimos 30 días y datos del último año se le pasan para no repetir · regla de no inventar datos · técnico
- 2026-12-08 · Prueba en el iPhone del flujo completo con audios reales (atajo manual y con la automatización de alarma): A → B sin música → abrir la canción → cierre de la locutora encima de la música (ducking) → la canción sigue. "Play Sound" espera a que termine cada audio. Se escuchó perfecto · el cierre se genera como audio aparte (las 2 últimas frases de la parte B, ~8 s) · usuario
- 2026-12-08 · Publicación: audios con nombre fijo (parte_a.mp3, parte_b.mp3, salida.mp3) + copia con fecha para el historial, y un manifiesto `hoy.json` (fecha, URLs, canción, `parte_b_fecha`) en la carpeta secreta del bucket público; el atajo solo necesita conocer la URL del manifiesto. Ficha del día (datos + guion + lo usado) en `fichas/AAAA-MM-DD.json` del bucket privado, para la app futura · el atajo no cambia día a día · técnico
- 2026-12-08 · Cron de la parte A a las 2:17 y 3:47 (Guatemala); el segundo no hace nada si ya existe la de hoy. Si falla Garmin o un colector, el programa sale sin ese dato; si falla Claude, sale una parte A corta de respaldo; si falla la voz del día, Zephyr · el cron de GitHub puede atrasarse o saltarse en horas pico, y el programa nunca debe quedarse mudo · técnico
- 2026-12-08 · Sesiones largas de Garmin (medir_sueno) recargan los tokens del bucket si otro proceso los renovó · el refresh token rota: dos procesos con tokens distintos podrían invalidar la sesión · técnico
- 2026-12-08 · Parte B medida en Actions: lista ~32 s después del disparo (arranque ~6 s, dependencias ~10 s, datos + guion + voz ~11 s); la parte A dura ~1.5 min · margen de sobra · técnico
- 2026-12-08 · Atajo final: dispara la parte B, reproduce la A solo si `hoy.json` es de hoy, espera (hasta ~90 s) a que `parte_b_fecha` sea hoy, reproduce B, abre la canción del manifiesto y suena el cierre encima; si la B no llega, abre la canción igual · técnico
- 2026-12-08 · Atajo "Snooze FM" armado y probado en el iPhone: dispara la B, suena la A, espera la B (bandera `Lista` = "Si"), suena la B, abre la canción y el cierre suena encima. Funcionó completo; el sueño salió "no sincronizado" porque esa noche el reloj no registró sueño · usuario
- 2026-12-08 · Ediciones especiales: lunes = Monday Recap (la semana que cerró, meta por meta, mejor día y arranque de la nueva); domingo = Sunday Edition (lo que aún se puede cerrar hoy, lo que ya no sin culpa, y agenda de la semana siguiente); ambas pueden llegar a 280 palabras · usuario (idea original)
- 2026-12-08 · Racha de pasos: días seguidos hasta ayer con ≥ 10,000 pasos, sobre 60 días de Garmin (una sola consulta); un día sin datos corta la racha. La locutora la celebra desde 2 días · técnico
- 2026-12-08 · Sin música de fondo bajo la voz; la música solo entra al final con la canción del día · usuario
- 2026-12-08 · Calificar canciones (👍/👎) se guarda en nuestra memoria (`calificaciones`, no se poda), no en YouTube Music: 👎 saca la canción de la rotación para siempre; 👍 la marca como favorita (vuelve en la mitad de la ventana y el guion lo sabe); el último voto manda · las cookies de YouTube Music caducan y romperían el atajo · técnico
- 2026-12-08 · Nueva Fase 4: centro de control, una app llamada "Snooze FM" en el iPhone (hoy, calificar con 👍/👎/⭐ y notificación, historial de 90 días, metas y progreso con edición, preferencias "solo mañana"/"para siempre" de voz, idioma, temas y canción, y estado del sistema). Dos locutores pasa a Fase 5 y el tablero de proyectos a Fase 6. No habrá semana de prueba aparte: se sigue desarrollando · usuario
- 2026-12-08 · Temas preferidos = tendencia, no restricción: se le pasan al guion como preferencia ("inclínate a estos cuando haya opciones parecidas"), sin sistema de pesos; se agrega uno solo si en la práctica no basta · usuario
- 2026-12-08 · Idioma: dos opciones separadas e independientes, el idioma del programa (en las preferencias del programa) y el idioma de la app (en los ajustes de la app) · usuario
- 2026-12-08 · Token del atajo regenerado tras exponerse en la conversación; probado desde el iPhone (Action disparada y completada) · usuario
- 2026-12-08 · Arquitectura del centro de control: app web instalable (PWA) + API propia pequeña en Cloud Run (mismo proyecto de Google) con token personal; las Actions siguen con el trabajo pesado (partes A y B). Descartadas: app nativa (cuenta de Apple, caduca cada 7 días) y llamar Actions desde la app (~30 s por botón, sin confirmación). Revisado por el abogado del diablo: "sí, con cambios" (endurecer el backend antes) · usuario
- 2026-12-08 · Todo en inglés por ahora (programa y app). Alternar idioma queda para cuando se abra a otras personas · usuario
- 2026-12-08 · Se quedan en la app el costo diario/mensual y las gráficas de Garmin · usuario
- 2026-12-08 · Forma de trabajo: ramas cortas por tarea + PR, aunque se trabaje solo; CI (ruff + pytest) en cada PR; dependencias fijas en `uv.lock` con PR semanal de Dependabot. Repo privado en plan gratis: `main` no se puede bloquear, la disciplina es manual · usuario
- 2026-12-08 · Orden: (1) base del repo, (2) endurecer el backend (hallazgos del abogado del diablo), (3) ampliar la ficha del día, (4) la app por pantallas · usuario
- 2026-12-08 · Diseño de la app (prototipo en Figma Make), ajustes: "Today" suma la agenda; "Why this one?" y el consejo de "Tonight" ya están; la duración de la canción no se muestra (solo sirve para la notificación); "Song request" se queda = preferencia de canción para el siguiente programa (artista, canción o mood) con alcance "solo mañana"/"para siempre", igual que los temas; idioma fijo en inglés; el aviso de Studio es de la sesión de Garmin (los enlaces iCal no caducan); sin botón "Test the show now"; el reproductor muestra la duración real (~2 min) · usuario
- 2026-12-08 · Las PRs se unen a `main` en cuanto pasa el CI · usuario
- 2026-12-08 · Si la parte A de hoy no existe, la B elige la canción (primera candidata, sin Claude) y deja `fecha` del manifiesto como estaba, para que el atajo no reproduzca una A vieja ni abra la canción de ayer. La B usa la voz del manifiesto (la misma que la A). La A publica `hoy.json` al final, después de la ficha y la memoria · técnico
- 2026-12-08 · Memoria con escritura condicional: cada Action guarda solo si nadie escribió desde que la leyó (generation de Cloud Storage); si hubo otra escritura, relee, reaplica sus cambios y reintenta. Si no se puede leer, el programa sale con memoria vacía y no la guarda. Bucket privado con versionado (versiones viejas se borran a los 30 días) para recuperar la memoria o las fichas si se dañan · técnico
- 2026-12-08 · Fallos que avisan: si una parte sale degradada (guion de respaldo, colector con error, sin canción, sin A de hoy, memoria ilegible), se publica igual y la Action termina en rojo para que GitHub mande correo. Los errores guardan tipo + mensaje corto sin URLs (las del calendario son secretas) · técnico
- 2026-12-08 · Tokens de Garmin con escritura condicional: si dos procesos renuevan a la vez, gana el primero que sube y el otro no lo pisa (en sesiones largas adopta los del bucket) · técnico
- 2026-12-08 · Los límites de palabras del prompt son orientativos: no se ajusta el prompt si un guion sale más largo · usuario
- 2026-12-08 · Calificaciones con tres niveles: `down` 👎 sale de la rotación, `up` 👍 sigue en la rotación normal, `favorita` ⭐ vuelve en la mitad del tiempo y la locutora lo sabe. Cada voto guarda `votado` (hora del voto) y manda el último emitido, para poder cambiar de opinión desde el historial · usuario (tres niveles)
- 2026-12-08 · Modo ensayo (`--ensayo`, input `ensayo` en las Actions) en lugar de `--prueba`: todo se lee y escribe bajo `ensayo/` (manifiesto, audios, fichas y memoria propios); solo los tokens de Garmin son los reales. Probar ya no pisa el programa del día · técnico
- 2026-12-08 · Ficha del día ampliada para la app: por qué de la canción, efeméride contada con enlace a Wikipedia, palabra con enlace a Merriam-Webster, conclusión del sueño y consejo para la noche (campos "for the app", no se leen), versión (commit, modelo, huella del prompt). El manifiesto lleva `cancion.duracion_s` (para el aviso de calificar) · técnico
- 2026-12-08 · Días con datos definitivos: cada noche, después de publicar la A, se reescriben `dias/AAAA-MM-DD.json` de los 3 días anteriores (actividad + sueño de la noche que terminó esa mañana); de ahí salen el historial y las gráficas. Si falla, la mañana no se entera (solo aviso) · técnico
- 2026-12-08 · Orquestación en `snooze/flujos.py` (parte_a, parte_b, calificar → Resultado con avisos); los scripts son CLI finos y la API reutiliza los flujos · técnico
- 2026-12-08 · API del centro de control: FastAPI en Cloud Run (`snooze-fm`, us-central1, 0–1 instancias, mismo servicio sirve la app web en `/` y los datos en `/api`). Token personal (Bearer) en Secret Manager (`snooze-api-token`). Cuentas: `snooze-fm-api` (ejecución: lee audios, lee/escribe el bucket privado) y `snooze-fm-deploy` (solo despliegue, la federación solo la entrega a pushes en main). Imágenes en Artifact Registry `snooze` (se conservan las 5 últimas). CD: `desplegar.yml` en cada push a main que toque la API/app; el CI construye la imagen en cada PR. FastAPI es dependencia opcional (`api`): las Actions de la mañana no la instalan · técnico
- 2026-12-08 · Este repo usa sujetos OIDC inmutables de GitHub (`repo:Czar272@110710742/snooze-fm@1487544155:ref:refs/heads/main`): los permisos de federación por sujeto deben usar ese formato, no `repo:Czar272/snooze-fm:...` · técnico
- 2026-12-08 · App web (PWA) en `app/`: React + Vite + TypeScript, el mismo stack y el mismo CSS del prototipo de Figma Make (sin Tailwind, el diseño no lo usa). Se compila dentro de la imagen de Cloud Run y la sirve la API en `/`. Primera pantalla: Today (canción con porqué y voto 👎/👍/⭐, sueño con conclusión y consejo, agenda, metas, clima, palabra, efeméride con enlaces) y el reproductor del programa (A → B → cierre). El token se pega una vez y queda en el dispositivo. Tema oscuro según el sistema (el ajuste manual llega con Preferences) · técnico
- 2026-12-08 · Pestaña Progress: semana de lunes a domingo con navegación a semanas pasadas (`/api/semana`, armada con `dias/`): pasos por día contra la meta, calorías de la semana y cuánto toca por día, días de ejercicio, minutos de intensidad, sueño por noche contra la meta, racha de pasos y las metas. Historial rellenado una vez con `scripts/rellenar_dias.py` (60 días) · usuario (pidió las gráficas de Garmin)
- 2026-12-08 · La app no se reinstala: index.html va sin caché y cada despliegue llega al abrirla; los assets con hash se guardan un año · técnico
- 2026-12-08 · Metas editables desde la app (Progress → Edit): `metas.yaml` son las de fábrica y `ajustes/ajustes.json` (bucket privado) guarda solo lo cambiado; `snooze.ajustes.metas()` las combina para todo el sistema (guion, semana, Progress). Intensidad y sueño pueden quedar en "Auto" (lo que diga Garmin). Si el bucket no responde, valen las del repo · usuario
- 2026-12-08 · App nativa vs web app: en iPhone no hay APK; una app nativa necesita Mac + Xcode y caduca cada 7 días sin la cuenta de desarrollador (US$99/año). Se queda la web app con ajustes de app nativa (sin zoom ni rebote, campos de 16 px, sin selección accidental); empaquetarla con Capacitor queda en IDEAS · usuario
- 2026-12-08 · TypeScript 7 (Dependabot) aceptado tras revisar el código actual sin errores; solo afecta la compilación · usuario
- 2026-12-09 · Pestaña History: lista de los programas de los últimos 90 días (lo que guarda el bucket de audio), agrupada por mes, de 20 en 20 programas reales (no por días del calendario, para no mostrar páginas vacías). Cada día abre su programa completo con la misma pantalla de Today ("AIRED"), su audio se puede volver a escuchar desde el reproductor de abajo y el voto se puede cambiar · técnico
- 2026-12-09 · Se quitó la duración de la canción de la tarjeta (quedó por error): la duración solo se usa por dentro · usuario
- 2026-12-09 · El cron de GitHub no disparó la parte A ninguna de las dos veces (2:17 y 3:47) en su primera noche: la mañana salió solo con la B. Se suma Cloud Scheduler (job `snooze-parte-a`, 2:15 Guatemala, 3 reintentos) que llama a `POST /api/programar/parte-a` con un ID token de Google de `snooze-fm-scheduler` (sin secretos guardados en el job); la API lanza el workflow con un token de GitHub de grano fino (solo este repo, solo Actions) en Secret Manager `snooze-github-token`. El cron de GitHub queda de respaldo; los disparos de más no hacen nada · gratis (≤3 jobs) · usuario
- 2026-12-09 · Respaldo de la mañana: si al apagar la alarma no hay A de hoy, la B la genera completa (sin recalcular dias/) y publica parte_b.mp3 = A + B, porque el atajo ya pasó el momento de reproducir la A. Probado en ensayo: 70 s del disparo al programa publicado (el atajo espera ~90 s) · usuario
- 2026-12-09 · Botón "Rebuild" al final de Today: lanza el workflow `rehacer` (A y B forzadas con los datos del momento, p. ej. tras agregar el sueño a mano) y avisa cuando termina consultando la corrida en GitHub · usuario
- 2026-12-09 · La compu se reinició de madrugada por Windows Update (2:58 y 3:10) y cortó `medir_sueno`; el Forerunner no registró sueño porque el modo sueño activaba el ahorro de energía (el usuario lo desactivó) · usuario
- 2026-12-09 · Preferencias (backend): en `ajustes.json` > "preferencias", con dos alcances, "siempre" y "manana". "manana" se guarda con la fecha del próximo programa (hoy si la parte A de hoy aún no se generó, de madrugada; si no, mañana) y cada campo no vacío reemplaza al de "siempre" ese día; después deja de contar sola. Campos: voz (una de las 6; vacía = la rotación), temas (hasta 8, tendencia para la efeméride, la palabra y los comentarios) y pedido de canción (texto libre) · técnico
- 2026-12-09 · Pedido de canción: primero hasta 3 de la playlist que coincidan por título o artista (aunque hayan sonado hace poco, nunca las 👎); si ninguna coincide, se busca en YouTube Music y se pasan como candidatas "fuera_de_playlist". El guion decide si de verdad son lo pedido (y resuelve los pedidos de mood con 15 candidatas). La B puede decir "you asked for it" · técnico
- 2026-12-09 · Rebuild: al terminar, aviso con OK que recarga la app; la espera sobrevive a la app en segundo plano. La canción y la voz se eligen por fecha, así que un Rebuild las repite (cambian el guion y los datos) · técnico
- 2026-12-09 · Votos con 4 estados: ❤️ favorita (se recomienda el doble), 👍 like (1.5 veces), sin voto (normal) y 👎 (no vuelve). Tocar el voto elegido lo quita (se guarda "ninguno"). El peso cuenta en el sorteo de candidatas y acorta la ventana sin repetir en la misma proporción. No se reproduce la canción dentro de la app (YouTube no permite solo el audio): el play sigue abriendo YouTube Music · usuario
- 2026-12-09 · Reproductor expandido: la parte A sale del guion en secciones con tema (saludo, clima, agenda, metas, efemeride, palabra, cierre); cada sección se sintetiza aparte y se unen, así se sabe al segundo dónde empieza cada tema (`linea` en la ficha y el manifiesto; duraciones con mutagen). La B es "sueno" y el cierre es "cancion". Los programas anteriores al 2026-12-10 no tienen línea: el reproductor muestra una portada fija · usuario
- 2026-12-09 · Studio: cada ficha guarda origen (scheduler, github-cron, alarma, rebuild, respaldo, manual; lo pone el workflow en SNOOZE_ORIGEN), hora, segundos y avisos. Costos estimados con la tabla `precios` de config.yaml (Sonnet 5.5 $2/$10 por millón de tokens; voz Chirp 3 HD $30 por millón de caracteres con 1 millón gratis al mes, a verificar en la factura). Las corridas se leen de GitHub con el mismo token del Rebuild · técnico
- 2026-12-09 · Notificación de calificar: Web Push con service worker (sin caché). La llave pública VAPID va en config.yaml; la privada en Secret Manager (snooze-vapid-privada) y en el secreto VAPID_PRIVATE_KEY. Las suscripciones viven en ajustes/suscripciones.json. El workflow de la B, solo cuando lo dispara la alarma, calcula cuándo termina la canción (duración de A, B y canción desde que empezó la corrida), espera y manda "Did you like it?"; si ya votaste o la B no se hizo en esa corrida, no manda nada · usuario
- 2026-12-09 · El Rebuild vive solo en Studio. La app se recarga sola si, tras un despliegue, sus archivos viejos ya no existen. Franja sólida bajo la hora y la batería para que no se vea el contenido borroso · usuario
- 2026-12-09 · Dos locutores con Chirp 3 HD línea por línea (gratis), no Gemini TTS (~$3/mes): la locutora del día y un co-locutor masculino (voz.copilotos; provisional Charon). Se turnan los temas con un pase por nombre; el cierre lo dice uno solo. Humor irreverente cercano al humor negro (estilo La Cotorrisa), con límites: nada de grupos, sexual, suicidio, ni burlas a víctimas reales de las efemérides · usuario
- 2026-12-09 · A una o dos voces según Preferences: Host voice y Co-host voice tienen "Off"; con las dos encendidas es a dos voces, apagando una sale a una (también solo el co-locutor). Las dos apagadas no se puede; si "solo mañana" apaga una y "siempre" la otra, gana mañana. Por defecto, a dos voces · usuario
- 2026-12-09 · Actitud e intensidad del humor en Preferences (mañana/siempre). Por defecto: Roast me, nivel 3 (Spicy), en config.yaml > estilo. Los niveles 4 y 5 tienen mínimos concretos (humor negro, chistes al gobierno en general, groserías, los locutores atacándose) porque sin ellos el guion salía tímido. Límites fijos en todos los niveles: nada contra grupos, nada sexual sobre personas reales, nada que aliente el suicidio, respeto a víctimas reales y no inventar datos de políticos · usuario
- 2026-12-09 · Nivel 6 "After Dark" (18+): humor sexual sobre Cesar y los locutores, humor negro sobre muerte, enfermedad y tragedias como tema, religiones como institución. Sin confirmación doble porque por ahora solo lo usa Cesar (ponerla si el proyecto se abre a otros). Siguen fuera, aun con consentimiento: odio contra grupos, contenido sexual sobre otras personas reales, alentar el suicidio e inventar hechos sobre personas reales · usuario

## Preguntas abiertas
- ¿Cuánto tarda el sueño en aparecer en Garmin tras despertar? Estimación indirecta del export (2026-12-08; hora de cálculo del Health Status vs. hora de despertar): 13 de 22 noches sincronizaron el mismo día (mediana ~50 min, rango 0–3.3 h); las otras 9 (41 %), días después. Conclusión: la sincronización en segundo plano no es fiable; falta medir en vivo con `garminconnect` abriendo Garmin Connect al despertar.
