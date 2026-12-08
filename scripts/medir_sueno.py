"""Fase 0 — ¿cuánto tarda el sueño en aparecer en Garmin tras despertar?

Consulta el sueño de hoy cada N minutos y registra cada cambio:
  1. cuándo aparece por primera vez (sleepTimeSeconds deja de ser null)
  2. cuándo aparece el puntaje de sueño
  3. cuándo queda "confirmado" (sleepWindowConfirmed)
y lo compara con la hora a la que despertaste (sleepEndTimestampGMT).

Usa los tokens del bucket privado (snooze.garmin.SesionGarmin), los mismos que las
Actions: si rotan, se suben de vuelta. Requiere `gcloud auth application-default login`.
Déjalo corriendo antes de dormir o al despertar, con el PC encendido;
termina solo cuando el sueño está confirmado o con Ctrl+C.
Cada consulta se agrega a out/garmin/medicion_sueno_<fecha>.jsonl.

Uso:  python scripts/medir_sueno.py [minutos_entre_consultas]   (por defecto 3)
"""

import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snooze.garmin import SesionGarmin  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent.parent / "out" / "garmin"


def hora_local(ms):
    """Hora local legible a partir de una marca GMT en milisegundos."""
    return datetime.fromtimestamp(ms / 1000).strftime("%H:%M") if ms else "—"


def main() -> None:
    intervalo = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    with SesionGarmin() as g:
        medir(g, intervalo)


def noche_objetivo(ahora: datetime) -> date:
    """El sueño se registra con la fecha en que despiertas: si se arranca de tarde/noche,
    se mide la de mañana (la de hoy ya está confirmada y terminaría al instante)."""
    return ahora.date() + timedelta(days=1) if ahora.hour >= 12 else ahora.date()


def medir(g: SesionGarmin, intervalo: float) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    objetivo = noche_objetivo(datetime.now()).isoformat()
    registro = OUT_DIR / f"medicion_sueno_{objetivo}.jsonl"
    print(f"Midiendo el sueño del {objetivo}, cada {intervalo:g} min. "
          f"Registro: {registro}  (Ctrl+C para salir)")

    anterior = None
    while True:
        hoy = objetivo
        ahora = datetime.now(timezone.utc)
        try:
            if g.recargar_si_cambio():  # la Action nocturna también usa Garmin
                print(f"{datetime.now():%H:%M} tokens recargados del bucket")
            dto = g.api.get_sleep_data(hoy).get("dailySleepDTO") or {}
            g.sincronizar()  # si los tokens rotaron, subirlos ya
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
