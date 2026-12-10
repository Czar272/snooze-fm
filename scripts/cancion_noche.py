"""La canción de mañana, elegida a las 10 p.m. (Cloud Scheduler → workflow cancion.yml).

Se publica en manana.json para que la automatización del cargador la abra y la pause;
la parte A de la madrugada usa la misma.
Uso:  python scripts/cancion_noche.py [--forzar] [--ensayo]
"""

import argparse

from snooze import almacen, flujos, preferencias, programa


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--ensayo", action="store_true")
    args = p.parse_args()
    if args.ensayo:
        almacen.activar_ensayo()
    # El próximo programa: mañana de noche; hoy si ya pasó la medianoche (antes de la A).
    hoy_json = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    dia = preferencias.proximo_programa(preferencias.ahora(), hoy_json.get("fecha"))
    r = flujos.cancion_de_manana(dia, args.forzar)
    print(r.resumen)
    programa.terminar(r.avisos)


if __name__ == "__main__":
    main()
