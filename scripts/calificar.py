"""Califica la canción de un programa (la lógica vive en snooze/flujos.py):
  down     👎 no me gusta: sale de la rotación para siempre
  up       👍 me gusta: sigue en la rotación normal
  favorita ❤️ vuelve en la mitad del tiempo y la locutora lo sabe · ninguno quita el voto
Se puede cambiar de opinión: manda el último voto emitido (hora del voto).

Uso:  python scripts/calificar.py down|up|favorita|ninguno [--fecha AAAA-MM-DD]
       --fecha: el programa cuya canción se califica (por defecto, el de hoy)
"""

import argparse
import sys
from datetime import date

from snooze import flujos, programa


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("voto", choices=list(flujos.VOTOS))
    p.add_argument("--fecha", type=date.fromisoformat)
    args = p.parse_args()
    dia = args.fecha or programa.hoy_local()
    try:
        c = flujos.calificar(args.voto, dia)
    except (LookupError, RuntimeError) as e:
        sys.exit(str(e))
    print(f"{flujos.VOTOS[args.voto]} {c['titulo']} — {c['artista']} ({dia})")


if __name__ == "__main__":
    main()
