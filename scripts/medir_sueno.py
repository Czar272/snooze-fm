"""Fase 0 — ¿cuánto tarda el sueño en aparecer en Garmin tras despertar?

Consulta el sueño de hoy cada N minutos y registra cada cambio:
  1. cuándo aparece por primera vez (sleepTimeSeconds deja de ser null)
  2. cuándo aparece el puntaje de sueño
  3. cuándo queda "confirmado" (sleepWindowConfirmed)
y lo compara con la hora a la que despertaste (sleepEndTimestampGMT).

Usa los tokens guardados por prueba_garmin.py (no pide contraseña).
Déjalo corriendo antes de dormir o al despertar, con el PC encendido;
termina solo cuando el sueño está confirmado o con Ctrl+C.
Cada consulta se agrega a out/garmin/medicion_sueno_<fecha>.jsonl.

Uso:  python scripts/medir_sueno.py [minutos_entre_consultas]   (por defecto 3)
"""

import json
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

from garminconnect import Garmin

TOKENSTORE = os.path.expanduser(os.getenv("GARMINTOKENS", "~/.garminconnect"))
OUT_DIR = Path(__file__).resolve().parent.parent / "out" / "garmin"


def hora_local(ms):
    """Hora local legible a partir de una marca GMT en milisegundos."""
    return datetime.fromtimestamp(ms / 1000).strftime("%H:%M") if ms else "—"


def main() -> None:
    intervalo = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    api = Garmin()
    api.login(TOKENSTORE)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    registro = OUT_DIR / f"medicion_sueno_{date.today()}.jsonl"
    print(f"Consultando cada {intervalo:g} min. Registro: {registro}  (Ctrl+C para salir)")

    anterior = None
    while True:
        hoy = date.today().isoformat()  # el sueño se registra con la fecha en que despiertas
        ahora = datetime.now(timezone.utc)
        try:
            dto = api.get_sleep_data(hoy).get("dailySleepDTO") or {}
        except Exception as e:  # noqa: BLE001 — red caída, token, etc.: reintentar
            print(f"{datetime.now():%H:%M} ⚠ {type(e).__name__}: {e}")
            time.sleep(intervalo * 60)
            continue

        fin = dto.get("sleepEndTimestampGMT")
        estado = {
            "dormido_s": dto.get("sleepTimeSeconds"),
            "puntaje": ((dto.get("sleepScores") or {}).get("overall") or {}).get("value"),
            "confirmado": dto.get("sleepWindowConfirmed"),
            "tipo_confirmacion": dto.get("sleepWindowConfirmationType"),
            "fin_gmt_ms": fin,
        }
        with registro.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"consulta_utc": ahora.isoformat(), **estado}) + "\n")

        if estado != anterior:
            retraso = ""
            if fin:
                minutos = (ahora.timestamp() * 1000 - fin) / 60000
                retraso = f" · {minutos:.0f} min después de despertar ({hora_local(fin)})"
            print(f"{datetime.now():%H:%M} CAMBIO → dormido={estado['dormido_s']} s, "
                  f"puntaje={estado['puntaje']}, confirmado={estado['confirmado']} "
                  f"({estado['tipo_confirmacion']}){retraso}")
            anterior = estado
        else:
            print(f"{datetime.now():%H:%M} sin cambios", end="\r")

        if estado["confirmado"] and estado["puntaje"] is not None:
            print("\n✔ Sueño completo y confirmado. Fin de la medición.")
            return
        time.sleep(intervalo * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nMedición detenida.")
