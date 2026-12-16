# App nativa de Snooze FM (Capacitor + Swift) y Apple Music

Fecha: 2026-12-15 · Estado: aprobado por Cesar (2026-12-16)

## Para qué

Cerrar la meta del 100 % del ROADMAP: *el programa a dos voces suena solo cada mañana al
apagar la alarma, **sin desbloquear el teléfono**, y se controla desde la app.* Hoy la
mañana depende de un atajo de iOS que pide Face ID para abrir YouTube Music, y de las
cookies de YouTube Music, que caducan. Cesar ya paga Apple Music y tiene una Mac.

La app nativa toma el lugar del atajo: la alarma es de la app y, al tocar Stop, la app hace
todo con el teléfono bloqueado. La música pasa a Apple Music y YouTube Music sale del
proyecto.

## Lo que ya está probado (prueba desechable, 2026-12-15)

En `~/Developer/personal/snooze-fm-prueba` (fuera del repo), iPhone 16 Pro Max con iOS 27,
**cuenta gratis de Apple (Personal Team)**:

- `MPMusicPlayerController.systemMusicPlayer.setQueue(with: [storeID])` pone una canción de
  Apple Music por su ID, sin MusicKit ni token de desarrollador.
- AlarmKit programa una alarma en pantalla completa con Stop. Requiere
  `NSAlarmKitUsageDescription` en un `Info.plist` propio: Xcode **ignora**
  `INFOPLIST_KEY_NSAlarmKitUsageDescription`.
- El `stopIntent` (un `LiveActivityIntent`) corre al tocar Stop **con el teléfono
  bloqueado** y puso la canción sin Face ID. Los botones de volumen también cuentan como Stop.
- `MPMediaQuery.playlists()` lee "Wake Up" de la biblioteca: 95 canciones, todas con
  `playbackStoreID`. El permiso es el mismo que el de reproducir.
- La app se compila e instala desde la terminal, también por red sin cable:
  `xcodebuild -allowProvisioningUpdates` + `xcrun devicectl device install app`. Equipo de
  firma: `LQT4436XRU` (Personal Team).

## Objetivos

1. Una sola app "Snooze FM" en el iPhone: la app web actual dentro de Capacitor, más una
   parte nativa en Swift.
2. La alarma la programa la app (AlarmKit), con hora y días configurables desde la app.
3. Al tocar Stop, con el teléfono bloqueado: se arranca la parte B, suena la A, después la B,
   luego la canción en Apple Music y el cierre encima, con la música bajada (ducking).
4. Las canciones salen de la playlist "Wake Up" de Apple Music: la app la sube al servidor y
   el servidor elige de ahí.
5. La app se renueva sola desde la Mac antes de que caduque (7 días) y avisa un día antes si
   no se pudo renovar.

## Fuera de esto (por ahora)

- La reescritura completa en SwiftUI: decidida para más adelante, como proyecto aparte. La
  parte nativa de ahora (alarma, reproductor, playlist) se escribe en Swift de forma que se
  pueda reutilizar tal cual en esa reescritura.
- Widgets, Isla Dinámica o pantalla de bloqueo propia.
- La cuenta paga de Apple Developer.
- Precarga nocturna en el iPhone con YouTube Music (H3): queda obsoleta.

## Lo que sería un fracaso aunque "funcione"

- Que suene la canción o el programa de otro día. Cesar tiene además una alarma del Reloj que
  no depende de la app: sin red, basta con que suene la alarma (ver "Sin red").
- Que haya que desbloquear el teléfono para cualquier paso de la mañana.
- Que se pierdan los votos (👍/❤️/👎) que ya tiene, o que vuelva a sonar una canción con 👎.
- Que la app web deje de funcionar en el navegador: Studio y el historial se siguen usando
  desde la Mac.

## Restricciones

- Cuenta gratis: la app caduca a los 7 días y no se pueden usar push nativas, iCloud ni el
  servicio de MusicKit. Sí funcionan AlarmKit, App Intents, MediaPlayer y notificaciones
  locales.
- La interfaz web de la app nativa se carga desde Cloud Run (`server.url` de Capacitor), así
  que los cambios de pantalla llegan sin reinstalar. Solo la parte nativa requiere
  reinstalar.
- No se suben credenciales al repo. La app nativa usa el mismo token personal de la API que
  ya usa la app web; nunca el token de GitHub.
- Backend en Python, GitHub Actions y Cloud Run, como hasta ahora.

## Enfoques considerados

- **A) App nativa chica (solo la mañana) + la app web aparte.** Lo más rápido, pero son dos
  íconos de Snooze FM. Descartado por Cesar.
- **B) La app web dentro de Capacitor + parte nativa en Swift.** Una sola app, sin reescribir
  las pantallas, que se actualizan solas desde Cloud Run. **Elegido por Cesar**, como paso
  previo a la reescritura en SwiftUI.
- **C) Reescritura completa en SwiftUI.** Es lo que más se siente nativo, pero son unas 2,500
  líneas de pantallas que ya funcionan. Decidido para más adelante.

## Diseño

### 1. Proyecto de iOS

- Capacitor agregado a `app/` (`app/ios/`), con `server.url` apuntando a la app en Cloud Run.
  En el navegador la app web sigue igual.
- Plugin nativo propio de Capacitor (`SnoozeNativo`) que expone a la web: programar o borrar
  la alarma, leer el estado de la alarma, subir la playlist ahora y saber si se está dentro
  de la app nativa (para mostrar o esconder las opciones de alarma).
- Código nativo (Swift), separado del plugin para reutilizarlo en la reescritura:
  - `Alarma`: AlarmKit, una alarma semanal (días + hora). Al reprogramar se borra la
    anterior.
  - `Manana`: el `stopIntent` (`LiveActivityIntent`) con la secuencia de la mañana.
  - `Reproductor`: sesión de audio (`AVAudioSession`, categoría de reproducción) para la A,
    la B y el cierre; Apple Music con `systemMusicPlayer`.
  - `Playlist`: lee "Wake Up" con `MPMediaQuery` y la sube a la API.
- `Info.plist` propio: `NSAlarmKitUsageDescription`, `NSAppleMusicUsageDescription`, modo de
  fondo `audio`.

### 2. La mañana (lo que hace el Stop)

1. Detener la alarma (`AlarmManager.stop`).
2. `POST /api/parte-b` (nuevo; la API lanza el workflow `parte_b.yml` como ya hace con
   Rebuild). Si falla, se sigue igual: la A suena y la B puede no llegar.
3. Leer `hoy.json` (público). Si `fecha` es hoy, reproducir `parte_a`.
4. Esperar a que `parte_b_fecha` sea hoy, consultando cada ~3 s, hasta ~90 s después de que
   termine la A (igual que el atajo). Si llega, reproducir `parte_b`.
5. Poner la canción del manifiesto en Apple Music por su ID y, encima, reproducir `salida`
   con la música bajada (`.duckOthers`). Al terminar la salida, la música vuelve a su volumen.
6. Programar una notificación local "Did you like it?" para cuando termine la canción
   (duración del manifiesto). Tocarla abre los votos en la app.

Si no hay A de hoy, el servidor genera la A dentro de la B (respaldo actual), así que basta
con reproducir lo que llegue.

**La A guardada en el teléfono desde la noche** *(pedido de Cesar)*: para que sin red suene
al menos la A. Sin push no hay forma de avisarle a la app cuando la A está lista, pero el
audio también se publica con fecha (`AAAA-MM-DD/parte_a.mp3`, ver `programa._subir`). La app
programa cada noche una **descarga en segundo plano** (`URLSession` en segundo plano con
`earliestBeginDate` ≈ 4:00 a.m., después del intento de las 2:15 y del reintento de las 3:47)
de la A **con la fecha de mañana**, de su `hoy.json` y del clip del snooze. Lo descargado se
guarda con su fecha. Refuerzos: también se intenta al abrir la app, al programar la alarma y
con `BGAppRefreshTask` (iOS no garantiza cuándo corre ninguno).

Al tocar Stop:
- Si hay una A guardada **con la fecha de hoy**, suena esa, con o sin red (empieza al
  instante). Si no, se baja `hoy.json` y se reproduce la A como hoy.
- Sin red, la parte B se salta. La canción se intenta igual; solo sonará si está descargada
  en Apple Music.
- Nunca suena nada de otro día. Si no hay nada de hoy, solo suena la alarma.
- Con red, pero sin A de hoy en `hoy.json`: la canción sale de la B o, si la B no llega, de
  `manana.json` si su fecha es hoy.

**Riesgo principal (primera tarea):** la prueba solo verificó que el Stop pone una canción
en la app Música. Falta probar que nuestro propio proceso puede reproducir ~3 min de audio
(A y B) con el teléfono bloqueado y encadenar los pasos sin que iOS lo suspenda. Si no se
puede, el plan B es que el Stop ponga una cola sin nuestro proceso, o generar un único audio
(A+B) en el servidor. Si la primera tarea falla, se vuelve a Cesar con la evidencia antes de
elegir: cada plan B sacrifica algo distinto (que suene al instante o que la B tenga el sueño
fresco).

### 3. Canciones: de YouTube Music a Apple Music

- `POST /api/playlist`: la app sube la lista
  `[{id (playbackStoreID), titulo, artista, album, duracion_s}]`. Se guarda en el bucket
  privado (`playlist.json`) con la fecha. La app la sube al abrirse, como mucho una vez al
  día, y con el botón "subir ahora".
- `cancion.py` lee `playlist.json` en lugar de `ytmusicapi`. El filtro, la ventana sin repetir
  y los pesos por voto no cambian. La ventana se ajusta sola al total (95 canciones → ~47 días).
- Portada: se busca con la búsqueda pública de iTunes por ID (`itunes.apple.com/lookup?id=`,
  país GT) cuando se elige la canción, y se guarda en la ficha.
- El enlace de la canción en el manifiesto y en las vistas pasa a ser el de Apple Music
  (`music.apple.com/...`); además se guarda el `id` de Apple para que la app nativa lo
  reproduzca.
- Pedido de canción fuera de la playlist (hoy busca en YouTube Music): pasa a la búsqueda
  pública de iTunes.
- **Migrar la memoria** *(decisión del diseño)*: script de una sola vez que empareja, por
  título + artista normalizados, los **votos** (`calificaciones`) y el **historial de
  canciones** (`canciones`, que usan la ventana sin repetir y la regla de artista) de IDs de
  YouTube a IDs de Apple Music. Lo que no empareje se lista para revisión manual. Los 👎 sin
  pareja se quedan en `calificaciones` con una clave `titulo|artista` normalizada, y
  `candidatas()` también filtra por esa clave, para que nunca vuelvan a sonar. Las fichas
  viejas conservan sus enlaces de YouTube (son historial).
- Se quita `ytmusicapi` y su configuración cuando todo lo anterior funcione.

### 3b. El botón de posponer (broma interna)

Cesar considera que posponer es una mala costumbre. La alarma lleva un botón secundario
"Snooze" que **no pospone**: al tocarlo suena un clip con la voz del locutor del día, *"Sike!
No one snoozes Snooze FM."*, y enseguida arranca la mañana igual que con Stop.
- El clip lo genera la parte A cada noche con la voz del día (`snooze.mp3`, también con fecha)
  y se baja junto con la A.
- Si no hay clip de hoy, suena uno de respaldo incluido en la app.
- Se implementa con el `secondaryIntent` de AlarmKit (botón con comportamiento `custom`, sin
  cuenta regresiva).

### 4. Ajustes de la alarma en la app

En Preferences, solo dentro de la app nativa: hora, días de la semana y un interruptor. Los
programa el plugin en AlarmKit. La hora también se guarda en `ajustes.json` del servidor,
para que Studio la muestre y para avisar si la A no está lista a esa hora.

### 5. Renovación cada 7 días

- Un `launchd` en la Mac corre cada día un script (en el repo, `ios/renovar.sh`). Si la firma
  vence en menos de 3 días, compila e instala por red. Si el iPhone no está en la red, lo
  intenta al día siguiente.
- La app nativa informa a la API la fecha en que vence su firma (la lee de su perfil de
  aprovisionamiento) cada vez que se abre. Studio muestra "Caduca el …" y, **un día antes**, un
  aviso en Studio y una notificación local de la app.
- Cesar lo pone además en su calendario cada 7 días.

### 6. Lo que se retira

- El atajo "Snooze FM" y su automatización de alarma: se dejan desactivados una semana como
  respaldo y después se borran.
- La notificación Web Push "Did you like it?" cuando dispara la app nativa *(decisión del
  diseño)*: `POST /api/parte-b` lanza el workflow con `SNOOZE_ORIGEN=app` y el paso "Avisar al
  terminar la canción" corre solo con origen `alarma` (el atajo). Así no llegan dos avisos; la
  local de la app lo reemplaza. Las suscripciones Web Push se quedan para el navegador.
- La precarga nocturna con YouTube Music (`/api/precarga`, `precargada`) y `manana.json`, que
  se queda solo para la canción elegida la noche anterior.

## Lo que queda a criterio de quien lo construya

- Estructura interna del código Swift y nombres, mientras la lógica de la mañana quede fuera
  del plugin de Capacitor.
- Cómo se ve la sección de alarma en Preferences (con el estilo actual de la app).
- Detalles de reintentos y tiempos de espera dentro de los márgenes de arriba.
- Cómo detectar en la web que corre dentro de Capacitor.

## Cambios tras la revisión del abogado del diablo (2026-12-15)

Estos cambios mandan sobre lo escrito arriba cuando lo contradicen.

1. **Renovación (verificado).** Recompilar no renueva: Xcode reutiliza el perfil vigente.
   Borrar el perfil local (`~/Library/Developer/Xcode/UserData/Provisioning Profiles/`) antes
   de compilar sí genera uno nuevo con 7 días más, y el iPhone lo aceptó (probado por red).
   `renovar.sh`:
   - borra el perfil, compila e instala;
   - lee el `ExpirationDate` del `.app` y falla si no avanzó;
   - informa la fecha a la API él mismo (la app no se abre al instalar);
   - corre en la sesión gráfica de Cesar (LaunchAgent, no LaunchDaemon), nunca entre las
     4:30 y las 9:00, e intenta a diario desde que falten 3 días.

   Si falla (iPhone bloqueado o fuera de la red, sesión de Apple ID vencida), Studio y la app
   avisan un día antes.
2. **Sin silencios en el audio.** Un solo reproductor propio (`AVQueuePlayer`) suena de punta
   a punta: A → relleno de silencio mientras se espera la B → B → salida. Así iOS nunca ve el
   proceso callado. El intent se declara también `AudioPlaybackIntent`; `perform()` arranca la
   secuencia y retorna. La sesión de audio es no mezclable (corta el podcast que estaba sonando
   antes de la alarma, como la acción "Pausar" del atajo), y al desactivarla no avisa a otras
   apps. Para la canción con la salida encima, la sesión pasa a mezclable con `.duckOthers`
   justo antes de `systemMusicPlayer.play()`. Si `prepareToPlay` falla, no se llama a `play()`:
   Música reanudaría la cola vieja (canción de otro día).
3. **La primera tarea prueba exactamente eso** en el iPhone, tras una noche entera bloqueado y
   con la app fuera de memoria: A, 60 s sin B, B, Música, salida con ducking. Si falla, se
   vuelve a Cesar antes de seguir.
4. **El origen `app` no apaga la espera del sueño.** `flujos.parte_b` trata `app` igual que
   `alarma`. `parte_b.yml` recibe dos inputs nuevos: `origen` y `inicio_a` (epoch real en que
   empezó a sonar la A, que manda la app). El límite de espera se calcula desde `inicio_a`, no
   desde el arranque del workflow. Studio (`estudio.py`) conoce el origen `app`. La app hace
   el POST en paralelo con la A, con un tiempo de espera corto: nunca retrasa la A.
5. **Votos y migración: mapa permanente, no reescritura.** Se guarda `mapa_canciones.json`
   (YouTube → Apple) y se resuelve en `votos()`, `calificar()` y las vistas. Así los votos
   viejos siguen apareciendo en el historial y un 👎 dado hoy a una ficha vieja bloquea la
   canción de Apple. El manifiesto y la ficha guardan `id`, `fuente` (`apple`/`youtube`),
   `url` y `portada` explícitos. Se eliminan los `split("v=")` (`flujos.py`, `vistas.py`,
   `avisar_cancion.py`) y la URL fabricada de YouTube en `vistas.py`. El cambio se publica
   antes de las 10 p.m., o se regenera `manana.json` en el momento.
6. **La A guardada se baja por el manifiesto, no por URL adivinada.** Primero `hoy.json`; solo
   si su `fecha` es el día objetivo (calculado en America/Guatemala) se baja la `parte_a` que
   indica, y se valida el estado HTTP y la duración contra `duracion_a`. Al tocar Stop con red,
   si el `hoy.json` vivo indica otra A (un Rebuild o un reintento), manda el vivo. Descarga en
   segundo plano (`earliestBeginDate`), y además al abrir la app y al programar la alarma.
7. **Configuración nativa.** El plugin tiene `configurar(token, urlManifiesto)`: lo llama la
   web al iniciar y lo guarda en el llavero con accesibilidad "después del primer desbloqueo".
   La A guardada usa la misma protección. Si el teléfono se reinició de madrugada y nunca se
   desbloqueó, solo suena la alarma (límite aceptado).
8. **Alarmas.** Una alarma por grupo de días con su hora (por ejemplo, entre semana y fin de
   semana; ver CONTEXT, alarma de 5:00 a 7:00 entre semana y desde las 6:00 los fines de
   semana). Al cambiar, primero se programa la nueva y después se cancela la vieja; si falla,
   la app lo muestra. Hay un candado "mañana en curso para la fecha X": Snooze ("Sike") y
   después Stop, o dos disparos, no superponen dos programas.
9. **Playlist.** El servidor rechaza una subida vacía o que pierda más de la mitad de las
   canciones (se queda con la anterior y avisa en Studio). La app sube la playlist al abrirse y
   también durante el Stop (en paralelo, sin bloquear nada).
10. **Interfaz remota.** El plugin expone su versión, y la web la comprueba antes de usar un
    método nuevo. Si la web no carga (sin red, Cloud Run caído), la app muestra una pantalla
    nativa mínima con el estado de la alarma.
11. **Zona horaria.** Todas las fechas de la app se calculan en America/Guatemala. De viaje
    puede no sonar el programa (límite aceptado).
12. **Snooze ("Sike").** Hay que probar en la primera tarea que el `secondaryIntent` detiene la
    alerta y puede iniciar audio. Si no, se deja para después.
13. **Experimento gratis:** dejar que la app de prueba caduque el 23 de diciembre con una
    alarma programada para después, y ver si suena y qué hace el Stop.
14. **Alarma del Reloj.** Cesar tiene una alarma del Reloj a la misma hora, independiente de la
    app. Según él no interfiere; su función es que, si un día la alarma de Snooze FM no suena,
    él igual se despierta. No se diseña nada alrededor de ella.
