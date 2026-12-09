"""Arma los episodios de podcast de los días que ya tienen audio y rehace el feed.

Uso:  python scripts/podcast.py [--ensayo]
"""

import sys
from datetime import date

from snooze import almacen, podcast


def main() -> None:
    if "--ensayo" in sys.argv:
        almacen.activar_ensayo()
    dias = sorted({x["nombre"][:10] for x in almacen.listar_publicos("/parte_b.mp3")})
    for d in dias:
        print(f"{d}: {'✔' if podcast.armar_episodio(date.fromisoformat(d)) else '—'}")
    print(f"Feed: {len(dias)} días publicados.")
    podcast.publicar_feed()


if __name__ == "__main__":
    main()
