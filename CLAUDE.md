# snooze-fm
Radio despertador personal: resumen matutino hablado en inglés (Garmin, metas, agenda, clima, dato curioso) + canción de YouTube Music, disparado al apagar la alarma del iPhone.

## Contexto
Lee CONTEXT.md antes de proponer cambios grandes. Plan en ROADMAP.md; ideas aparcadas en IDEAS.md.

## Stack / estructura
- Python, ejecutado en GitHub Actions (cron nocturno = parte A; workflow_dispatch desde Atajos = parte B).
- Datos: `garminconnect` (no oficial), Open-Meteo, Wikipedia "On this day", calendario por URL iCal secreta.
- Música: `ytmusicapi` (no oficial), playlist "Wake Up".
- Guion: API de Claude (Sonnet). Voz: Google Cloud TTS Chirp 3 HD (en-US).
- Audio: `ffmpeg` (mezcla, división programa/salida).
- Almacenamiento: Google Cloud Storage (audios + feed podcast); memoria anti-repetición en JSON en el bucket privado.
- Cliente: Atajos de iOS (automatización "Alarma → al detenerse").

## Reglas de trabajo
- Al completar una tarea, márcala en ROADMAP.md.
- Registra decisiones relevantes en CONTEXT.md > Decisiones tomadas.
- Ideas fuera de alcance → IDEAS.md.
- Nunca subas credenciales ni URLs secretas al repo: van en secretos de GitHub / `.env` ignorado.
- La locutora no inventa datos sobre canciones o artistas; ante la duda, solo juego de palabras.
- Comunicación en español; el contenido del programa es en inglés.
