# Investigación — snooze-fm
Fecha: 2026-12-07 (precios consultados en esa fecha; verificar antes de pagar)

## Presupuesto (~2 min diarios, ~1,700–2,000 caracteres/día, ~62k/mes)
| Pieza | Opción | Costo/mes |
|---|---|---|
| Guion | API de Claude, Sonnet 5 ($2/$10 por millón de tokens entrada/salida); ~3k entrada + ~800 salida/día | ~$0.40 |
| Voz | Google Cloud TTS Chirp 3 HD: primer millón de caracteres/mes gratis, luego $30/millón | $0 |
| Alternativa voz | ElevenLabs Starter ~$6/mes, 30k créditos (Flash/Turbo = 0.5 crédito/carácter ≈ 60k caracteres) | descartado |
| Actions, Open-Meteo, Wikipedia, Cloud Storage | capas gratuitas (GCS: 5 GB en us-central1/us-east1/us-west1) | $0 |

- La API de Claude se paga aparte del plan de claude.ai (saldo prepagado en la Console).
- Google TTS requiere facturación activa: poner alerta de presupuesto de $1.
- Chirp 3 HD tiene voces es-ES, es-US y en-US; nombres tipo Aoede, Despina, Callirrhoe.

## Datos de Garmin
- No hay datos "en vivo": reloj → app del teléfono (Bluetooth) → nube de Garmin → web/API.
- Pasos y calorías de ayer: completos a medianoche. Sueño: se cierra al despertar → parte B.
- `garminconnect` (Python, no oficial) puede romperse; la API oficial de Garmin requiere aprobación de empresa.
- Garmin Connect tiene metas de pasos y minutos de intensidad; no parece tener meta semanal de calorías → `metas.yaml`.

## YouTube Music
- Sin API oficial. `ytmusicapi` (no oficial) lee Me gusta, playlists e historial y edita playlists.
- El historial no da conteo de reproducciones (no se puede saber "la más escuchada").

## iOS / Atajos
- Automatización "Alarma → al detenerse" disponible.
- Probado 2026-12-07: "Leer texto", "Play Sound" y la automatización completa bajan el volumen de YouTube Music sin pausarlo y lo suben al terminar (ducking).
- Conexión Claude ↔ Apple Salud: beta solo EE. UU., planes Pro/Max.
- App nativa gratis: compilar en GitHub Actions macOS + instalar con SideStore/AltStore (Apple ID gratis, renovar cada 7 días).
- AlarmKit (iOS 26) permite alarmas en apps de terceros; descartado por riesgo de caducidad de la app.

## Riesgos principales
1. Librerías no oficiales (Garmin, YouTube Music).
2. Latencia de la parte B (arranque de Actions + sincronización del sueño).
3. Atajos con teléfono bloqueado.
4. Datos personales en audios → rutas no adivinables, credenciales en secretos.
