"""Parte B del programa (la dispara el atajo al apagar la alarma). La lógica vive en
snooze/flujos.py.

Uso:  python scripts/parte_b.py [--forzar] [--ensayo] [--fecha AAAA-MM-DD]
"""

import argparse
from datetime import date

from snooze import almacen, flujos, programa


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--ensayo", action="store_true", help="publicar en ensayo/")
    p.add_argument("--fecha", type=date.fromisoformat)
    args = p.parse_args()
    if args.ensayo:
        almacen.activar_ensayo()
        print("Modo ensayo: todo va a la carpeta ensayo/")
    r = flujos.parte_b(args.fecha or programa.hoy_local(), args.forzar)
    print(r.resumen)
    programa.terminar(r.avisos)


if __name__ == "__main__":
    main()
