"""Vista previa del programa: junta los datos reales, escribe las partes A y B con Claude
y (opcional) las sintetiza para escucharlas. No toca la memoria anti-repetición.

Uso:
  python scripts/ver_guion.py                      # programa de hoy
  python scripts/ver_guion.py --fecha 2026-12-09   # otro día
  python scripts/ver_guion.py --sueno 2026-12-07   # usar el sueño de otra noche (prueba)
  python scripts/ver_guion.py --audio              # además genera out/guion/*.mp3
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snooze import guion  # noqa: E402
from snooze.config import RAIZ, config  # noqa: E402
from snooze.datos import datos_parte_a, datos_parte_b  # noqa: E402
from snooze.garmin import SesionGarmin  # noqa: E402
from snooze.memoria import Memoria  # noqa: E402
from snooze.voz import sintetizar, voz_del_dia  # noqa: E402

OUT = RAIZ / "out" / "guion"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--fecha", type=date.fromisoformat, default=date.today())
    p.add_argument("--sueno", type=date.fromisoformat, help="fecha del sueño a usar (prueba)")
    p.add_argument("--audio", action="store_true")
    args = p.parse_args()
    hoy = args.fecha
    OUT.mkdir(parents=True, exist_ok=True)

    memoria = Memoria.cargar()
    with SesionGarmin() as g:
        datos_a = datos_parte_a(hoy, memoria, g)
        datos_b = datos_parte_b(args.sueno or hoy, memoria, g)
    datos_b["fecha"] = hoy.isoformat()

    a = guion.generar_parte_a(datos_a)
    elegida = next((c for c in datos_a["candidatas_cancion"] if c["id"] == a["cancion_id"]), None)
    b = guion.generar_parte_b(datos_b, a["guion"], elegida)

    (OUT / f"datos_{hoy}.json").write_text(
        json.dumps({"a": datos_a, "b": datos_b}, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / f"guion_{hoy}.json").write_text(
        json.dumps({"a": a, "b": b, "cancion": elegida}, ensure_ascii=False, indent=1), encoding="utf-8")

    for nombre, parte in (("PARTE A", a), ("PARTE B", b)):
        palabras = len(parte["guion"].split())
        print(f"\n===== {nombre} · {palabras} palabras (~{palabras / 150:.1f} min) · {parte['_uso']} =====\n")
        print(parte["guion"])
    if elegida:
        print(f"\nCanción: {elegida['titulo']} — {elegida['artista']}  https://music.youtube.com/watch?v={elegida['id']}")
    print(f"Chistes: {a['chistes'] + b['chistes']}  ·  dato curioso: {a['dato_curioso'] or b['dato_curioso'] or '—'}")
    if datos_a["errores"] or datos_b["errores"]:
        print(f"Errores de colectores: {datos_a['errores'] + datos_b['errores']}")

    if args.audio:
        voz = voz_del_dia(hoy, config()["voz"]["opciones"])
        for letra, parte in (("a", a), ("b", b)):
            destino = OUT / f"parte_{letra}_{hoy}.mp3"
            sintetizar(parte["guion"], voz, destino)
            print(f"Audio {letra.upper()} ({voz}): {destino}")


if __name__ == "__main__":
    main()
