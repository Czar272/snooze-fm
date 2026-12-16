# La mañana nativa — Plan de implementación (parte 1 de 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** La app "Snooze FM" nativa (Capacitor + Swift) pone la alarma, y al tocar Stop con el teléfono bloqueado reproduce A → B → canción de Apple Music → salida con ducking, sin el atajo.

**Architecture:** La app web actual se empaqueta con Capacitor cargando la interfaz desde Cloud Run (`server.url`). La lógica pura (fechas, qué reproducir) vive en un paquete Swift local con pruebas en la Mac (`swift test`); la parte con iOS (AlarmKit, audio, intents) vive en el target de la app y se verifica en el iPhone. El backend gana `POST /api/parte-b`, `GET /api/nativo` y el ID de Apple Music de la canción en el manifiesto.

**Tech Stack:** Python 3 / FastAPI / pytest (backend), GitHub Actions, Capacitor 8 (iOS, SPM), Swift 6, AlarmKit, AppIntents, AVFoundation, MediaPlayer, UserNotifications, `xcodebuild` + `xcrun devicectl` (Capacitor genera el proyecto de Xcode).

**Spec:** `docs/superpowers/specs/2026-12-15-app-nativa-design.md` (manda la sección "Cambios tras la revisión" cuando contradice lo anterior).

**Partes siguientes (planes aparte):** 2 = mudanza a Apple Music en el servidor (playlist subida por la app, mapa YouTube→Apple, votos). 3 = renovación automática, aviso de caducidad en Studio y clip "Sike" generado cada noche.

## Global Constraints

- iPhone con iOS 27; Xcode 27.3; cuenta gratis, equipo `LQT4436XRU`; iPhone UDID `00008140-000E28192242801C`.
- `NSAlarmKitUsageDescription` va en un `Info.plist` propio (Xcode ignora `INFOPLIST_KEY_NSAlarmKitUsageDescription`).
- Fechas de la app siempre en `America/Guatemala`. Nunca se reproduce nada cuya fecha no sea hoy.
- La app no guarda el token de GitHub; usa el token personal de la API (llavero, accesibilidad `afterFirstUnlock`).
- La URL de Cloud Run y la carpeta secreta del bucket no se escriben en el repo: `server.url` sale de `CAP_SERVER_URL` en `.env` al sincronizar; la URL del manifiesto la da `GET /api/nativo`.
- Sin `uv --env-file` (imprime secretos si falla).
- Commits en conventional commits, sin mención de Claude ni de IA; rama + PR; se une con CI verde.
- Mensajes al usuario en español; textos de la app en inglés (como el resto de la app).

## Review Focus

1. **Silencio entre la A y la B** (la B tarda hasta ~60 s): el audio no debe cortarse ni la app suspenderse → Task 1 lo prueba en el iPhone; Task 5 usa relleno de silencio.
2. **Fecha vieja en el manifiesto o en la A guardada** (fallo de la noche, Rebuild): no suena nada de otro día → pruebas de `planDeManana` en Task 3.
3. **La canción no está disponible en Apple Music o no hay red**: no se llama a `play()` y Música no reanuda una cola vieja → Task 5, paso de verificación.
4. **Doble disparo** (Snooze y luego Stop; dos toques): un solo programa → prueba del candado en Task 3.
5. **Origen `app` sin la espera del sueño** (regresión del arreglo del 15/12) → `test_parte_b_origen_app_espera_el_sueno` en Task 2.

---

### Task 1: Prueba de audio de punta a punta en el iPhone (puerta)

Se hace en la app desechable `~/Developer/personal/snooze-fm-prueba` (fuera del repo). Si falla, **se detiene el plan** y se le lleva a Cesar la evidencia (spec, cambio 3).

**Files:**
- Modify: `~/Developer/personal/snooze-fm-prueba/Prueba/App.swift`
- Modify: `~/Developer/personal/snooze-fm-prueba/project.yml` (modo de fondo `audio`: `INFOPLIST_KEY_UIBackgroundModes` no sirve; agregar `UIBackgroundModes = [audio]` al `Prueba/Info.plist`)

- [ ] **Step 1:** `StopIntent` conforma `LiveActivityIntent` **y** `AudioPlaybackIntent`; `perform()` lanza la secuencia en un `Task` y retorna `.result()` de inmediato.
- [ ] **Step 2:** Secuencia con un único `AVQueuePlayer` (sesión `.playback`, no mezclable): MP3 de la A de hoy (URL `parte_a` de `hoy.json`, copiada a mano como constante de prueba) → 60 s de silencio (`silencio.m4a` de 60 s incluido en el bundle, generado con `ffmpeg -f lavfi -i anullsrc=r=44100:cl=mono -t 60 -c:a aac silencio.m4a`) → MP3 de la B → al terminar: sesión a `.playback` con `[.mixWithOthers, .duckOthers]`, `systemMusicPlayer.setQueue(with: ["692624266"])`, `try await prepareToPlay()` y solo si no falla `play()` → MP3 de `salida` encima → al terminar la salida, `setActive(false)` sin `.notifyOthersOnDeactivation`.
- [ ] **Step 3:** `SnoozeIntent` (`LiveActivityIntent`) como `secondaryIntent` con botón "Snooze" y `secondaryButtonBehavior: .custom`: reproduce con `AVAudioPlayer` un clip incluido (`sike.m4a`, generado con `say -v Samantha "Sike! No one snoozes Snooze FM" -o sike.aiff && ffmpeg -i sike.aiff sike.m4a`) y luego llama a la misma secuencia.
- [ ] **Step 4:** Compilar e instalar por red:
  Run: `cd ~/Developer/personal/snooze-fm-prueba && xcodegen generate -q && xcodebuild -project PruebaSnooze.xcodeproj -scheme PruebaSnooze -destination 'id=00008140-000E28192242801C' -allowProvisioningUpdates -derivedDataPath build build && xcrun devicectl device install app --device 00008140-000E28192242801C build/Build/Products/Debug-iphoneos/PruebaSnooze.app`
  Expected: `BUILD SUCCEEDED` y `App installed:`
- [ ] **Step 5:** Cesar programa la alarma para su hora real de mañana (botón nuevo "Alarma mañana a las HH:MM"), deja el teléfono bloqueado toda la noche y, al sonar, toca Stop sin desbloquear. Otro día prueba Snooze.
  Expected: suenan A, 60 s de silencio, B, Modjo y la salida encima con la música bajada; Snooze dice "Sike!" y arranca igual; un podcast que sonaba antes no reanuda.
- [ ] **Step 6:** Registrar el resultado en `CONTEXT.md > Decisiones tomadas` (fecha, qué pasó en cada pieza). Si algo falla: detener el plan y llevar la evidencia a Cesar.

---

### Task 2: Backend para la app nativa

**Files:**
- Modify: `snooze/acciones.py`, `snooze/api.py`, `snooze/flujos.py`, `snooze/estudio.py`, `snooze/programa.py`, `snooze/cancion.py`
- Modify: `.github/workflows/parte_b.yml`
- Test: `tests/test_api.py`, `tests/test_flujos.py`, `tests/test_memoria_cancion.py`

**Interfaces:**
- Produces:
  - `acciones.lanzar(accion: str, inputs: dict | None = None) -> None` (los `inputs` se mezclan sobre los fijos de `ACCIONES`); nueva acción `"parte-b": ("parte_b.yml", {"origen": "app"})`.
  - `POST /api/parte-b` con cuerpo `{"inicio_a": int | null}` (epoch en segundos) → `{"lanzada": "parte-b"}`.
  - `GET /api/nativo` → `{"manifiesto": str, "manana": str, "version_api": 1}` (URLs públicas de `hoy.json` y `manana.json`).
  - `cancion.apple_id(titulo: str, artista: str) -> str | None` (búsqueda pública `https://itunes.apple.com/search?term=…&entity=song&country=gt&limit=5`; primer resultado cuyo título y artista normalizados coincidan; `None` si no hay o si falla la red, timeout 10 s).
  - El manifiesto (`programa.datos_cancion`) agrega `"apple_id": str | None`.
  - `flujos.ORIGENES_ALARMA = {"alarma", "app"}`.

- [ ] **Step 1: Tests que fallan**

```python
# tests/test_flujos.py
def test_parte_b_origen_app_espera_el_sueno(monkeypatch):
    monkeypatch.setenv("SNOOZE_ORIGEN", "app")
    assert flujos._origen() in flujos.ORIGENES_ALARMA


def test_limite_desde_inicio_a(monkeypatch):
    monkeypatch.setenv("INICIO_A", "5000")
    assert flujos._inicio_disparo() == 5000.0


# tests/test_api.py
def test_parte_b_lanza_con_origen_app_e_inicio(cliente, monkeypatch):
    llamadas = []
    monkeypatch.setattr(api.acciones, "lanzar", lambda a, inputs=None: llamadas.append((a, inputs)))
    r = cliente.post("/api/parte-b", json={"inicio_a": 1765900000}, headers=AUT)
    assert r.status_code == 200 and llamadas == [("parte-b", {"inicio_a": "1765900000"})]


def test_nativo_da_las_urls(cliente, monkeypatch):
    monkeypatch.setattr(api.almacen, "url_publica", lambda n: f"https://x/{n}")
    v = cliente.get("/api/nativo", headers=AUT).json()
    assert v == {
        "manifiesto": "https://x/hoy.json",
        "manana": "https://x/manana.json",
        "version_api": 1,
    }


# tests/test_memoria_cancion.py
def test_apple_id_por_titulo_y_artista(monkeypatch):
    resultados = {
        "results": [
            {
                "trackId": 1838792700,
                "trackName": "Lady (Hear Me Tonight) [Remix]",
                "artistName": "Modjo, X",
            },
            {"trackId": 692624266, "trackName": "Lady (Hear Me Tonight)", "artistName": "Modjo"},
        ]
    }
    monkeypatch.setattr(cancion.requests, "get", lambda *a, **k: Resp(resultados))
    assert cancion.apple_id("Lady (Hear Me Tonight)", "Modjo") == "692624266"


def test_apple_id_sin_red_es_none(monkeypatch):
    def falla(*a, **k):
        raise cancion.requests.ConnectionError()

    monkeypatch.setattr(cancion.requests, "get", falla)
    assert cancion.apple_id("X", "Y") is None
```

(`AUT` y `Resp` son los ayudantes de cabecera y respuesta falsa que ya usan esos archivos; si no existen, se definen en el archivo de prueba.)

- [ ] **Step 2:** Run: `uv run pytest -q tests/test_flujos.py tests/test_api.py tests/test_memoria_cancion.py` — Expected: FAIL (atributos inexistentes).
- [ ] **Step 3:** Implementar:
  - `flujos._inicio_disparo() -> float`: `INICIO_A` si existe, si no `INICIO`, si no `time.time()`; `parte_b` usa `_origen() in ORIGENES_ALARMA` y `_inicio_disparo()`.
  - `acciones.lanzar` con `inputs`; `api.parte_b` convierte `inicio_a` a `str` (GitHub solo acepta strings) y omite la clave si es `None`.
  - `estudio.ORIGENES["app"] = "Snooze FM app"`.
  - `programa.datos_cancion` agrega `apple_id` llamando a `cancion.apple_id` solo si la canción no lo trae ya.
  - `parte_b.yml`: inputs `origen` (string, default `""`) e `inicio_a` (string, default `""`); `SNOOZE_ORIGEN: ${{ inputs.origen || (inputs.forzar && 'manual' || 'alarma') }}`; `INICIO_A: ${{ inputs.inicio_a }}` en el paso de la B; el paso "Avisar al terminar la canción" agrega `&& inputs.origen != 'app'`.
- [ ] **Step 4:** Run: `uv run pytest -q && uv run ruff check . && uv run ruff format --check .` — Expected: todo pasa.
- [ ] **Step 5:** Commit `feat: la API lanza la parte B para la app nativa y el manifiesto trae el ID de Apple Music`; PR; unir con CI verde. Tras el despliegue, `curl` autenticado a `/api/nativo` devuelve las dos URLs.

---

### Task 3: Paquete Swift `SnoozeNucleo` (lógica pura, probada en la Mac)

**Files:**
- Create: `app/ios/SnoozeNucleo/Package.swift` (iOS 26 + macOS 15, sin dependencias)
- Create: `app/ios/SnoozeNucleo/Sources/SnoozeNucleo/Manifiesto.swift`, `Plan.swift`, `Candado.swift`
- Test: `app/ios/SnoozeNucleo/Tests/SnoozeNucleoTests/PlanTests.swift`, `CandadoTests.swift`

**Interfaces:**
- Produces:
  - `struct Manifiesto: Decodable { fecha: String?; parte_a: URL?; parte_b: URL?; salida: URL?; parte_b_fecha: String?; duracion_a: Double?; cancion: CancionManifiesto? }`, `struct CancionManifiesto: Decodable { titulo: String; artista: String; apple_id: String?; duracion_s: Double? }`.
  - `func hoyEnGuatemala(_ ahora: Date = .now) -> String` (`yyyy-MM-dd`, zona `America/Guatemala`).
  - `struct AGuardada { fecha: String; archivo: URL; duracion: Double }`.
  - `enum FuenteA: Equatable { guardada(URL), remota(URL), ninguna }`.
  - `struct PlanManana: Equatable { a: FuenteA; esperarB: Bool; appleID: String? }`.
  - `func planDeManana(hoy: String, guardada: AGuardada?, vivo: Manifiesto?) -> PlanManana`.
  - `final class Candado { init(defaults: UserDefaults); func tomar(fecha: String) -> Bool }` (true solo la primera vez por fecha).

- [ ] **Step 1: Tests que fallan** (`PlanTests.swift`)

```swift
func testSinRedUsaLaGuardadaDeHoyYSaltaLaB() {
    let g = AGuardada(fecha: "2026-12-17", archivo: URL(fileURLWithPath: "/a.mp3"), duracion: 150)
    XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: g, vivo: nil),
                   PlanManana(a: .guardada(g.archivo), esperarB: false, appleID: nil))
}
func testGuardadaViejaNoSuena() {
    let g = AGuardada(fecha: "2026-12-16", archivo: URL(fileURLWithPath: "/a.mp3"), duracion: 150)
    XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: g, vivo: nil),
                   PlanManana(a: .ninguna, esperarB: false, appleID: nil))
}
func testElVivoMandaSiDiceOtraA() {  // Rebuild o reintento después de la descarga
    let g = AGuardada(fecha: "2026-12-17", archivo: URL(fileURLWithPath: "/vieja.mp3"), duracion: 150)
    let vivo = manifiesto(fecha: "2026-12-17", parteA: "https://b/2026-12-17/parte_a.mp3", duracionA: 171, appleID: "692624266")
    XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: g, vivo: vivo),
                   PlanManana(a: .remota(URL(string: "https://b/2026-12-17/parte_a.mp3")!), esperarB: true, appleID: "692624266"))
}
func testManifiestoDeAyerNoDaCancionNiA() {
    let vivo = manifiesto(fecha: "2026-12-16", parteA: "https://b/p.mp3", duracionA: 150, appleID: "1")
    XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: nil, vivo: vivo),
                   PlanManana(a: .ninguna, esperarB: true, appleID: nil))
}
func testHoyEnGuatemalaCambiaALas6UTC() {
    XCTAssertEqual(hoyEnGuatemala(ISO8601DateFormatter().date(from: "2026-12-17T05:59:00Z")!), "2026-12-16")
    XCTAssertEqual(hoyEnGuatemala(ISO8601DateFormatter().date(from: "2026-12-17T06:00:00Z")!), "2026-12-17")
}
```

`CandadoTests.swift`: `tomar("2026-12-17")` → true; otra vez → false; `tomar("2026-12-18")` → true (con un `UserDefaults(suiteName:)` limpio).

Regla (cuando la guardada y el vivo coinciden en fecha y duración ±1 s, gana la guardada; `esperarB` es true siempre que haya `vivo`, porque con red la B se pide aunque no haya A de hoy).

- [ ] **Step 2:** Run: `cd app/ios/SnoozeNucleo && swift test` — Expected: FAIL (no compila).
- [ ] **Step 3:** Implementar `Manifiesto.swift`, `Plan.swift`, `Candado.swift` con esas firmas.
- [ ] **Step 4:** Run: `swift test` — Expected: todos pasan.
- [ ] **Step 5:** Agregar `swift test` de `app/ios/SnoozeNucleo` al CI (`.github/workflows/ci.yml`, job nuevo en `macos-latest`). Commit `feat: núcleo de la mañana nativa en Swift (qué reproducir y candado)`.

---

### Task 4: Capacitor y proyecto de iOS

**Files:**
- Modify: `app/package.json` (dependencias `@capacitor/core`, `@capacitor/ios`; dev `@capacitor/cli`)
- Create: `app/capacitor.config.ts` (`appId: "fm.snooze.app"`, `appName: "Snooze FM"`, `webDir: "dist"`, `server.url: process.env.CAP_SERVER_URL`, `ios.contentInset: "always"`, `server.errorPath: "sin-red.html"`)
- Create: `app/public/sin-red.html` (página local si Cloud Run no carga: "No connection. Your alarm is still set; the show will play what it saved.")
- Create: `app/ios/` (generado por `npx cap add ios`)
- Create: `app/ios/App/App/Info.plist` (agregar `NSAlarmKitUsageDescription`, `NSAppleMusicUsageDescription`, `UIBackgroundModes: [audio, fetch]`)
- Create: `ios/instalar.sh` (en la raíz: compila `app/ios/App/App.xcodeproj` con equipo `LQT4436XRU` y `-allowProvisioningUpdates`, e instala por `devicectl`; acepta `--renovar`, que primero borra los perfiles de `~/Library/Developer/Xcode/UserData/Provisioning Profiles/` y al final imprime el `ExpirationDate` del `embedded.mobileprovision`)
- Modify: `.gitignore` (`app/ios/App/build/`, `app/ios/**/xcuserdata/`)
- Modify: `app/ios/App/App.xcodeproj` (referencia local al paquete `SnoozeNucleo`)

- [ ] **Step 1:** `cd app && npm i @capacitor/core @capacitor/ios && npm i -D @capacitor/cli && npx cap add ios`.
- [ ] **Step 2:** `set -a; . ../.env; set +a; npx cap sync ios` (exige `CAP_SERVER_URL` en `.env`; si falta, `capacitor.config.ts` lanza un error claro).
- [ ] **Step 3:** Run: `ios/instalar.sh` — Expected: `BUILD SUCCEEDED`, `App installed:`; en el iPhone la app "Snooze FM" abre la interfaz de Cloud Run y pide el token como hoy.
- [ ] **Step 4:** Run: `ios/instalar.sh --renovar` — Expected: imprime un `ExpirationDate` 7 días después de ahora.
- [ ] **Step 5:** Verificar que la app web en el navegador sigue igual (`npm run build` pasa). Commit `feat: la app web empaquetada como app de iOS con Capacitor`.

---

### Task 5: Reproductor, mañana e intents (target de la app)

**Files:**
- Create: `app/ios/App/App/Nativo/Config.swift` — `enum Config { static func guardar(token: String, manifiesto: URL); static var token: String?; static var manifiesto: URL? }` (llavero `kSecAttrAccessibleAfterFirstUnlock`; manifiesto en `UserDefaults`).
- Create: `app/ios/App/App/Nativo/Descargas.swift` — `enum Descargas { static func manifiesto() async -> Manifiesto?; static func aGuardada() -> AGuardada?; static func guardarA(desde: Manifiesto) async }` (timeout 4 s para el manifiesto; valida HTTP 200 y duración contra `duracion_a` ±2 s; archivos en `Application Support` con protección `completeUntilFirstUserAuthentication`).
- Create: `app/ios/App/App/Nativo/Reproductor.swift` — `@MainActor final class Reproductor { static let shared; func tocar(plan: PlanManana, esperarB: () async -> URL?) async }`: la secuencia de Task 1, con `silencio.m4a` de 10 s en bucle mientras `esperarB` no resuelva (máx. hasta 90 s después del fin de la A); la canción solo si `plan.appleID` existe y `prepareToPlay` no falla; si no hay canción, la salida suena sola. Al empezar la canción programa una notificación local (`UNUserNotificationCenter`, título "Did you like it?", cuerpo con título y artista) para cuando termine (`cancion.duracion_s`); tocarla abre la app en Today.
- Create: `app/ios/App/App/Nativo/Manana.swift` — `enum Manana { static func empezar(clip: URL?) async }`: `Candado.tomar(hoyEnGuatemala())` o salir; en paralelo `POST /api/parte-b` (`inicio_a` = ahora, timeout 5 s, errores ignorados); `planDeManana` con la guardada y el manifiesto vivo; `Reproductor.tocar`; `esperarB` sondea el manifiesto cada 3 s hasta `parte_b_fecha == hoy`.
- Create: `app/ios/App/App/Nativo/Intents.swift` — `StopIntent` y `SnoozeIntent` (de Task 1, ahora llamando a `Manana.empezar`), ambos `LiveActivityIntent & AudioPlaybackIntent`, con `alarmaID: String`.
- Create: `app/ios/App/App/Nativo/Recursos/silencio.m4a` (10 s), `sike.m4a` (de Task 1).

- [ ] **Step 1:** Implementar los cinco archivos con esas firmas, usando `SnoozeNucleo`.
- [ ] **Step 2:** Run: `ios/instalar.sh` — Expected: `BUILD SUCCEEDED`, `App installed:`.
- [ ] **Step 3:** Verificación en el iPhone (con Task 6 todavía sin hacer se usa un botón de depuración temporal "Debug: alarm in 2 min" en `AppDelegate`, que se borra en Task 6): alarma, bloquear, Stop. Expected: A, B, canción de Apple Music del manifiesto y salida con ducking; en Studio la corrida dice origen "Snooze FM app" y la B esperó el sueño si no estaba.
- [ ] **Step 4:** Verificación de fallos: modo avión antes de la alarma con una A guardada de hoy → suena solo la A; manifiesto con `apple_id` nulo → no suena ninguna canción vieja.
- [ ] **Step 5:** Commit `feat: la mañana completa al tocar Stop, con el teléfono bloqueado`.

---

### Task 6: Alarmas y plugin para la app web

**Files:**
- Create: `app/ios/App/App/Nativo/Alarmas.swift` — `struct GrupoAlarma: Codable { dias: [Locale.Weekday]; hora: Int; minuto: Int; activa: Bool }`; `enum Alarmas { static func programar(_ grupos: [GrupoAlarma]) async throws; static func estado() -> [GrupoAlarma] }`: programa las nuevas (`.relative` con `.weekly(dias)`, `stopIntent`/`secondaryIntent` de Task 5, botón secundario "Snooze") y solo después cancela las anteriores; guarda los grupos en `UserDefaults`.
- Create: `app/ios/App/App/Nativo/SnoozeNativoPlugin.swift` — plugin Capacitor `SnoozeNativo` con `version()` → `{version: 1}`, `configurar({token, manifiesto})`, `programarAlarmas({grupos})`, `estadoAlarmas()` → `{grupos}`.
- Create: `app/src/nativo.ts` — `export const enApp: boolean` (`Capacitor.isNativePlatform()`), `export async function versionNativa(): Promise<number>` y envoltorios tipados de los tres métodos.
- Modify: `app/src/App.tsx` — al iniciar, dentro de la app y con token, `configurar({token, manifiesto})` con lo de `GET /api/nativo`.
- Modify: `app/src/Preferences.tsx` — sección "Alarm" (solo si `enApp` y `versionNativa() >= 1`): dos grupos, "Weekdays" (lun–vie) y "Weekend" (sáb–dom), cada uno con hora y un interruptor; al guardar llama a `programarAlarmas`; si lanza error, muestra "Couldn't set the alarm: …".
- Modify: `app/src/api.ts` — `nativo(): Promise<{manifiesto: string; manana: string; version_api: number}>`.

- [ ] **Step 1:** Implementar; borrar el botón de depuración de Task 5.
- [ ] **Step 2:** Run: `cd app && npm run build` — Expected: sin errores de tipos.
- [ ] **Step 3:** Desplegar la web (PR + CI) y `ios/instalar.sh`. Expected: en Preferences dentro de la app aparece "Alarm"; en el navegador no.
- [ ] **Step 4:** Verificación en el iPhone: programar "Weekdays" a 2 min de ahora (con el día de hoy), bloquear, Stop → la mañana completa. Cambiar la hora y comprobar que queda una sola alarma por grupo (`estadoAlarmas`).
- [ ] **Step 5:** Commit `feat: la alarma de Snooze FM se configura desde la app`.

---

### Task 7: La A guardada desde la noche

**Files:**
- Modify: `app/ios/App/App/Nativo/Descargas.swift` — `static func programarNocturna()`: `URLSession` en segundo plano (`fm.snooze.app.nocturna`) que pide `hoy.json` con `earliestBeginDate` = 4:00 a.m. de la próxima mañana en Guatemala; al terminar, si `fecha` es esa mañana, encola `parte_a`; `AppDelegate.application(_:handleEventsForBackgroundURLSession:)` la reanuda. También `BGAppRefreshTask` (`fm.snooze.app.refresco`, en `BGTaskSchedulerPermittedIdentifiers`) que llama a `guardarA` y a `programarNocturna`.
- Modify: `app/ios/App/App/AppDelegate.swift` — llamar a `guardarA` y `programarNocturna` al abrir la app y al programar alarmas.

- [ ] **Step 1:** Implementar.
- [ ] **Step 2:** `ios/instalar.sh`; abrir la app una vez en la noche y no volver a abrirla.
- [ ] **Step 3:** Verificación a la mañana siguiente, antes de la alarma: en modo avión, tocar Stop → suena la A guardada de hoy. Registrar en `CONTEXT.md` a qué hora corrió la descarga (log con `os.Logger`, categoría `nocturna`, visto en Consola de la Mac).
- [ ] **Step 4:** Commit `feat: la parte A queda guardada en el teléfono desde la noche`.

---

### Task 8: Retirar el atajo y cerrar la parte 1

**Files:**
- Modify: `ROADMAP.md` (local): nueva fase "H6 — App nativa" con las tareas de las tres partes; marcar las de la parte 1; tachar "Precarga nocturna (iPhone)" como reemplazada.
- Modify: `CONTEXT.md` (local): decisiones de la parte 1.
- Modify: `README.md`: cómo instalar y renovar con `ios/instalar.sh`.

- [ ] **Step 1:** Cesar desactiva la automatización "Alarma → al detenerse" del atajo (no la borra); se queda así una semana.
- [ ] **Step 2:** Actualizar los tres archivos. Commit `docs: instalar y renovar la app nativa`; PR; unir con CI verde.
