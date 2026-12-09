"""Parte A del programa (cron nocturno): datos → guion → canción → audio → manifiesto,
ficha del día y memoria anti-repetición.

Si la parte A de hoy ya está publicada, no hace nada (el cron corre dos veces por si
GitHub se atrasa o se salta la primera). --forzar la regenera.

Uso:  python scripts/parte_a.py [--forzar] [--fecha AAAA-MM-DD] [--prueba]
       --prueba: publica pero no anota nada en la memoria anti-repetición
"""

import argparse
import traceback
from datetime import date

from snooze import almacen, cancion, guion, programa
from snooze.datos import datos_parte_a
from snooze.garmin import SesionGarmin
from snooze.memoria import Memoria


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--fecha", type=date.fromisoformat)
    p.add_argument("--prueba", action="store_true")
    args = p.parse_args()
    hoy = args.fecha or programa.hoy_local()

    actual = almacen.leer_json_publico(programa.MANIFIESTO)
    if actual and actual.get("fecha") == hoy.isoformat() and not args.forzar:
        print(f"La parte A del {hoy} ya está publicada; nada que hacer.")
        return

    memoria = Memoria.cargar()
    try:
        with SesionGarmin() as g:
            datos = datos_parte_a(hoy, memoria, g)
    except Exception as e:  # noqa: BLE001 — sin Garmin el programa sale igual
        print(f"⚠ Garmin no disponible: {type(e).__name__}")
        datos = datos_parte_a(hoy, memoria, None)
        datos["errores"].append(f"garmin: {type(e).__name__}")

    try:
        a = guion.generar_parte_a(datos)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        print("⚠ Falló el guion con Claude: se usa la versión corta de respaldo.")
        a = guion.respaldo_parte_a(datos)

    cands = datos["candidatas_cancion"]
    elegida = next((c for c in cands if c["id"] == a["cancion_id"]), None) or cancion.respaldo(
        cands
    )

    # Orden: audio → ficha → memoria → manifiesto. El manifiesto va al final porque es lo
    # que el reintento de las 3:47 revisa para saber si la A de hoy quedó completa.
    manifiesto = programa.preparar_parte_a(hoy, a["guion"], elegida)
    programa.guardar_ficha(
        hoy, "parte_a", {"datos": datos, "guion": a, "cancion": elegida, "voz": manifiesto["voz"]}
    )
    if not args.prueba:
        programa.registrar_en_memoria(memoria, hoy, a, elegida, datos.get("palabra_del_dia"))
        memoria.guardar(hoy)
    programa.publicar_manifiesto(manifiesto)

    palabras = len(a["guion"].split())
    print(
        f"✔ Parte A del {hoy} publicada · {palabras} palabras · voz {manifiesto['voz']} · "
        f"canción: {elegida['titulo'] + ' — ' + elegida['artista'] if elegida else '—'}"
    )
    if datos["errores"]:
        print(f"⚠ Colectores con error: {datos['errores']}")


if __name__ == "__main__":
    main()
