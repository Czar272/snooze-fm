"""Parte A del programa (cron nocturno). La lógica vive en snooze/flujos.py.

Si la parte A de hoy ya está publicada, no hace nada (el cron corre dos veces por si
GitHub se atrasa o se salta la primera). --forzar la regenera.

Uso:  python scripts/parte_a.py [--forzar] [--fecha AAAA-MM-DD] [--ensayo]
       --ensayo: todo va a la carpeta ensayo/ (no toca el programa real ni su memoria)
"""

import argparse
from datetime import date

from snooze import almacen, flujos, programa


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--fecha", type=date.fromisoformat)
    p.add_argument("--ensayo", action="store_true", help="publicar en ensayo/")
    args = p.parse_args()
    if args.ensayo:
        almacen.activar_ensayo()
        print("Modo ensayo: todo va a la carpeta ensayo/")
    r = flujos.parte_a(args.fecha or programa.hoy_local(), args.forzar)
    print(r.resumen)
    programa.terminar(r.avisos)


if __name__ == "__main__":
    main()
