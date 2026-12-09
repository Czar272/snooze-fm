"""Al terminar la canción de la mañana, manda "Did you like it?" a la app.

Corre en el workflow de la parte B justo después de publicarla, solo cuando la disparó
la alarma (SNOOZE_ORIGEN=alarma). Calcula cuándo termina la canción con la duración de
los audios y de la canción, espera y manda la notificación; tocarla abre los votos.
INICIO (segundos epoch) = cuándo empezó la corrida, ≈ cuándo el atajo empezó la parte A.

Uso:  python scripts/avisar_cancion.py [--ya]   (--ya: sin esperar, para probar)
"""

import argparse
import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import requests

from snooze import almacen, notificaciones, programa
from snooze.memoria import Memoria

ESPERA_MAXIMA = 15 * 60  # nunca esperar más de esto (algo raro pasó)


def duracion(url: str | None) -> float:
    if not url:
        return 0.0
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / "a.mp3"
        mp3.write_bytes(requests.get(url, timeout=30).content)
        return programa.duracion_mp3(mp3)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--ya", action="store_true", help="mandarla sin esperar")
    args = p.parse_args()
    if os.getenv("SNOOZE_ORIGEN", "manual") != "alarma" and not args.ya:
        print("No la disparó la alarma: sin notificación.")
        return

    hoy = programa.hoy_local()
    m = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    cancion = m.get("cancion")
    if m.get("parte_b_fecha") != hoy.isoformat() or not cancion:
        print("No hay parte B o canción de hoy: sin notificación.")
        return

    if not args.ya:
        inicio = float(os.getenv("INICIO") or time.time())
        # Si la B ya estaba hecha (el atajo se disparó dos veces), ya se avisó antes.
        ficha = almacen.leer_json_privado(f"fichas/{hoy.isoformat()}.json") or {}
        generada = (ficha.get("parte_b") or {}).get("generada")
        if generada and datetime.fromisoformat(generada).timestamp() < inicio - 60:
            print("La parte B no se hizo en esta corrida: sin notificación.")
            return
        dur_a = duracion(m.get("parte_a")) if m.get("fecha") == hoy.isoformat() else 0.0
        dur_b = duracion(m.get("parte_b"))
        fin = notificaciones.momento_de_avisar(
            inicio, time.time(), dur_a, dur_b, cancion.get("duracion_s") or 240
        )
        espera = min(max(0.0, fin - time.time()), ESPERA_MAXIMA)
        print(f"La canción termina en ~{espera:.0f} s; esperando…")
        time.sleep(espera)

    id_cancion = cancion["url"].split("v=")[-1]
    if Memoria.cargar().votos().get(id_cancion):
        print("Ya la calificaste: sin notificación.")
        return
    r = notificaciones.enviar(
        "Did you like it?",
        f"{cancion['titulo']} — {cancion['artista']}. Tap to rate today's song.",
        f"/?calificar={hoy.isoformat()}",
    )
    print(f"Notificación: {r}")
    if r["fallidas"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
