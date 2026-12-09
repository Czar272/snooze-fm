"""Parte A del programa (cron nocturno): datos → guion → canción → audio → manifiesto,
ficha del día y memoria anti-repetición.

Si la parte A de hoy ya está publicada, no hace nada (el cron corre dos veces por si
GitHub se atrasa o se salta la primera). --forzar la regenera.

Uso:  python scripts/parte_a.py [--forzar] [--fecha AAAA-MM-DD] [--ensayo]
       --ensayo: todo va a la carpeta ensayo/ (no toca el programa real ni su memoria)
"""

import argparse
import traceback
from datetime import date

from snooze import almacen, cancion, guion, programa
from snooze.colector_garmin import recolectar_dias
from snooze.config import metas
from snooze.datos import datos_parte_a, describir_error
from snooze.garmin import SesionGarmin
from snooze.memoria import Memoria


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--fecha", type=date.fromisoformat)
    p.add_argument("--ensayo", action="store_true", help="publicar en ensayo/")
    args = p.parse_args()
    if args.ensayo:
        almacen.activar_ensayo()
        print("Modo ensayo: todo va a la carpeta ensayo/")
    hoy = args.fecha or programa.hoy_local()

    actual = almacen.leer_json_publico(programa.MANIFIESTO)
    if actual and actual.get("fecha") == hoy.isoformat() and not args.forzar:
        print(f"La parte A del {hoy} ya está publicada; nada que hacer.")
        return

    avisos = []
    memoria = Memoria.cargar()
    if memoria.version is None:
        avisos.append("memoria ilegible: no se guardó nada en ella")
    try:
        with SesionGarmin() as g:
            datos = datos_parte_a(hoy, memoria, g)
    except Exception as e:  # noqa: BLE001 — sin la sesión de Garmin el programa sale igual
        print(f"⚠ Sesión de Garmin no disponible: {describir_error(e)}")
        datos = datos_parte_a(hoy, memoria, None)
        datos["errores"].append(f"sesion_garmin: {describir_error(e)}")

    try:
        a = guion.generar_parte_a(datos)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        print("⚠ Falló el guion con Claude: se usa la versión corta de respaldo.")
        a = guion.respaldo_parte_a(datos)
        avisos.append(f"guion de respaldo: {describir_error(e)}")

    cands = datos["candidatas_cancion"]
    elegida = next((c for c in cands if c["id"] == a["cancion_id"]), None) or cancion.respaldo(
        cands
    )

    # Orden: audio → ficha → memoria → manifiesto. El manifiesto va al final porque es lo
    # que el reintento de las 3:47 revisa para saber si la A de hoy quedó completa.
    manifiesto = programa.preparar_parte_a(hoy, a["guion"], elegida)
    programa.guardar_ficha(
        hoy,
        "parte_a",
        {
            "datos": datos,
            "guion": a,
            "cancion": elegida,
            "voz": manifiesto["voz"],
            "efemeride": programa.efemeride_elegida(datos, a),
        },
    )
    # en ensayo, la memoria (y la ficha) son las de ensayo/
    programa.registrar_en_memoria(memoria, hoy, a, elegida, datos.get("palabra_del_dia"))
    memoria.guardar(hoy)
    programa.publicar_manifiesto(manifiesto)

    # Ya con el programa publicado (si esto falla, la mañana no se entera): los días
    # anteriores con datos definitivos de Garmin, para el historial de la app.
    try:
        with SesionGarmin() as g:
            for dia in recolectar_dias(g.api, hoy, metas()):
                almacen.escribir_json_privado(f"dias/{dia['fecha']}.json", dia)
    except Exception as e:  # noqa: BLE001
        avisos.append(f"dias anteriores: {describir_error(e)}")

    palabras = len(a["guion"].split())
    print(
        f"✔ Parte A del {hoy} publicada · {palabras} palabras · voz {manifiesto['voz']} · "
        f"canción: {elegida['titulo'] + ' — ' + elegida['artista'] if elegida else '—'}"
    )
    if elegida is None:
        avisos.append("sin canción: la playlist no respondió")
    programa.terminar(avisos + datos["errores"])


if __name__ == "__main__":
    main()
