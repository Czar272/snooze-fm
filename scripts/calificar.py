"""Califica la canción de un programa. Se guarda en la memoria:
  down     👎 no me gusta: sale de la rotación para siempre
  up       👍 me gusta: sigue en la rotación normal
  favorita ⭐ vuelve en la mitad del tiempo y la locutora lo sabe
Se puede cambiar de opinión: manda el último voto emitido (hora del voto).

Uso:  python scripts/calificar.py down|up|favorita [--fecha AAAA-MM-DD]
       --fecha: el programa cuya canción se califica (por defecto, el de hoy)
"""

import argparse
import sys
from datetime import date, datetime
from zoneinfo import ZoneInfo

from snooze import almacen, programa
from snooze.config import config
from snooze.memoria import Memoria

EMOJI = {"down": "👎", "up": "👍", "favorita": "⭐"}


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
    p.add_argument("voto", choices=list(EMOJI))
    p.add_argument("--fecha", type=date.fromisoformat)
    args = p.parse_args()
    dia = args.fecha or programa.hoy_local()

    c = cancion_del_dia(dia)
    if c is None:
        sys.exit(f"No hay canción registrada para el {dia}.")
    memoria = Memoria.cargar()
    memoria.registrar(
        "calificaciones",
        dia,
        {
            "id": c["id"],
            "titulo": c["titulo"],
            "artista": c["artista"],
            "voto": args.voto,
            "votado": datetime.now(ZoneInfo(config()["zona_horaria"])).isoformat(
                timespec="seconds"
            ),
        },
    )
    memoria.guardar(dia)
    print(f"{EMOJI[args.voto]} {c['titulo']} — {c['artista']} ({dia})")


if __name__ == "__main__":
    main()
