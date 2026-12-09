"""Califica la canción del día (👍/👎) desde el atajo. Se guarda en la memoria:
👎 la saca de la rotación para siempre; 👍 la marca como favorita (vuelve en la mitad
del tiempo y la locutora lo sabe). Se puede cambiar de opinión: el último voto manda.

Uso:  python scripts/calificar.py up|down [--fecha AAAA-MM-DD]
"""

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snooze import almacen, programa  # noqa: E402
from snooze.memoria import Memoria  # noqa: E402


def cancion_del_dia(dia: date) -> dict | None:
    ficha = almacen.leer_json_privado(f"fichas/{dia.isoformat()}.json") or {}
    elegida = (ficha.get("parte_a") or {}).get("cancion")
    if elegida:
        return elegida
    manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    c = manifiesto.get("cancion")
    if manifiesto.get("fecha") == dia.isoformat() and c:
        return {"id": c["url"].split("v=")[-1], "titulo": c["titulo"], "artista": c["artista"]}
    return None


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("voto", choices=["up", "down"])
    p.add_argument("--fecha", type=date.fromisoformat)
    args = p.parse_args()
    dia = args.fecha or programa.hoy_local()

    c = cancion_del_dia(dia)
    if c is None:
        sys.exit(f"No hay canción registrada para el {dia}.")
    memoria = Memoria.cargar()
    memoria.registrar("calificaciones", dia, {"id": c["id"], "titulo": c["titulo"],
                                              "artista": c["artista"], "voto": args.voto})
    memoria.guardar(dia)
    print(f"{'👍' if args.voto == 'up' else '👎'} {c['titulo']} — {c['artista']} ({dia})")


if __name__ == "__main__":
    main()
