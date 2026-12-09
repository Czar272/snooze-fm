"""Rellena dias/AAAA-MM-DD.json hacia atrás con datos definitivos de Garmin (para el
historial y las gráficas de la app). La parte A ya reescribe los últimos 3 días cada
noche; esto es para llenar el pasado una vez, o después de días sin programa.

Uso:  python scripts/rellenar_dias.py [--dias 60] [--ensayo]
"""

import argparse

from snooze import almacen, programa
from snooze.ajustes import metas
from snooze.colector_garmin import recolectar_dias
from snooze.garmin import SesionGarmin


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--dias", type=int, default=60)
    p.add_argument("--ensayo", action="store_true")
    args = p.parse_args()
    if args.ensayo:
        almacen.activar_ensayo()
    hoy = programa.hoy_local()
    with SesionGarmin() as g:
        dias = recolectar_dias(g.api, hoy, metas(), n=args.dias)
    for d in dias:
        almacen.escribir_json_privado(f"dias/{d['fecha']}.json", d)
    con_datos = sum(1 for d in dias if not d["actividad"]["sin_datos"])
    print(
        f"✔ {len(dias)} días escritos ({dias[0]['fecha']} → {dias[-1]['fecha']}), {con_datos} con datos"
    )


if __name__ == "__main__":
    main()
