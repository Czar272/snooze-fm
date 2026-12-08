"""Fase 1 — prueba de infraestructura de punta a punta (local o en Actions).

1. Garmin con tokens del bucket privado (y reescritura si rotan)
2. Voz del día + síntesis con Google TTS
3. Subida del audio a la carpeta secreta y descarga pública sin caché

Uso:  python scripts/prueba_infra.py
"""

import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from snooze import almacen  # noqa: E402
from snooze.config import config  # noqa: E402
from snooze.garmin import SesionGarmin  # noqa: E402
from snooze.voz import sintetizar, voz_del_dia  # noqa: E402


def main() -> None:
    hoy = date.today()
    ayer = hoy - timedelta(days=1)

    with SesionGarmin() as g:
        pasos = g.api.get_stats(ayer.isoformat()).get("totalSteps")
    print(f"1) Garmin OK · pasos de ayer ({ayer}): {pasos}")

    voz = voz_del_dia(hoy, config()["voz"]["opciones"])
    texto = (f"This is Snooze FM, running a quick systems check. "
             f"Yesterday you walked {pasos if pasos is not None else 'an unknown number of'} steps. "
             f"Everything is working. Back to sleep!")
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / "prueba.mp3"
        sintetizar(texto, voz, mp3)
        print(f"2) Voz OK · {voz} · {mp3.stat().st_size:,} bytes")
        url = almacen.subir_audio(mp3, "prueba_infra.mp3")

    r = requests.head(url, timeout=30)
    ok = r.status_code == 200 and r.headers.get("Cache-Control") == "no-store"
    print(f"3) Audio público {'OK' if ok else 'FALLÓ'} · HTTP {r.status_code} · "
          f"Cache-Control: {r.headers.get('Cache-Control')}")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
