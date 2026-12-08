# Ideas, extensiones y alternativas — snooze-fm

## Extensiones a futuro
- Integración con el tablero de proyectos (avances, deadlines) → Fase 5.
- Dos locutores en conversación → Fase 4.
- Alarmas dentro de una app propia (AlarmKit, iOS 26+): solo si algún día se paga la cuenta de desarrollador de Apple ($99/año) y la app deja de caducar cada 7 días. Ventaja: saber la hora exacta de la alarma y pregenerar la parte B.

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
- Parte B en función serverless (Vercel/Cloud Run): solo si GitHub Actions es demasiado lento por la mañana.

## Mejoras pendientes de evaluar
- Quitar la música de fondo libre de derechos si no gusta.
- Analizar estrés/Body Battery (motivo original de la conversación) y mencionarlo cuando sea útil.
