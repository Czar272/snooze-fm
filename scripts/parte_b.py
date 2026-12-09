"""Parte B del programa (la dispara el atajo al apagar la alarma): sueño → guion →
audio de la B y de su cierre → manifiesto (parte_b_fecha = hoy), ficha y memoria.

Tiene que terminar mientras suena la parte A (~1.5 min). Si la B de hoy ya existe
(el atajo se disparó dos veces), no hace nada salvo con --forzar.

Uso:  python scripts/parte_b.py [--forzar] [--ensayo] [--fecha AAAA-MM-DD]
"""

import argparse
import time
import traceback
from datetime import date

from snooze import almacen, cancion, guion, programa
from snooze.config import config
from snooze.datos import datos_parte_b, describir_error
from snooze.garmin import SesionGarmin
from snooze.memoria import Memoria


def elegir_cancion_sin_a(hoy: date, memoria: Memoria) -> dict | None:
    """La primera candidata del día (sin Claude, para no gastar tiempo); None si falla."""
    try:
        canciones = cancion.cargar_playlist(config()["musica"]["playlist_id"])
        return cancion.respaldo(cancion.candidatas(canciones, memoria, hoy))
    except Exception as e:  # noqa: BLE001
        print(f"⚠ No se pudo elegir canción: {type(e).__name__}")
        return None


def main() -> None:
    inicio = time.monotonic()
    p = argparse.ArgumentParser()
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--ensayo", action="store_true", help="publicar en ensayo/")
    p.add_argument("--fecha", type=date.fromisoformat)
    args = p.parse_args()
    if args.ensayo:
        almacen.activar_ensayo()
        print("Modo ensayo: todo va a la carpeta ensayo/")
    hoy = args.fecha or programa.hoy_local()

    manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    if manifiesto.get("parte_b_fecha") == hoy.isoformat() and not args.forzar:
        print(f"La parte B del {hoy} ya está publicada; nada que hacer.")
        return

    ficha = almacen.leer_json_privado(f"fichas/{hoy.isoformat()}.json") or {}
    parte_a = ficha.get("parte_a") or {}
    texto_a = (parte_a.get("guion") or {}).get("guion", "")
    elegida = parte_a.get("cancion")

    avisos = []
    memoria = Memoria.cargar()
    if memoria.version is None:
        avisos.append("memoria ilegible: no se guardó nada en ella")
    if not parte_a:
        avisos.append("no había parte A de hoy")
    elegida_por_b = None
    if elegida is None:  # no hay A de hoy: la B elige la canción para no repetir la de ayer
        elegida_por_b = elegir_cancion_sin_a(hoy, memoria)
        elegida = elegida_por_b
        print(f"⚠ Sin parte A de hoy; canción elegida por la B: {elegida and elegida['titulo']}")
    try:
        with SesionGarmin() as g:
            datos = datos_parte_b(hoy, memoria, g)
    except Exception as e:  # noqa: BLE001
        print(f"⚠ Sesión de Garmin no disponible: {describir_error(e)}")
        datos = datos_parte_b(hoy, memoria, None)
        datos["errores"].append(f"sesion_garmin: {describir_error(e)}")
    print(
        f"Datos listos en {time.monotonic() - inicio:.0f} s · sueño disponible: {datos['sueno'].get('disponible')}"
    )

    try:
        b = guion.generar_parte_b(datos, texto_a, elegida)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        print("⚠ Falló el guion con Claude: se usa la versión corta de respaldo.")
        b = guion.respaldo_parte_b(datos, elegida)
        avisos.append(f"guion de respaldo: {describir_error(e)}")
    print(f"Guion listo en {time.monotonic() - inicio:.0f} s")

    programa.publicar_parte_b(hoy, b["guion"], elegida, b.get("cierre"))
    programa.guardar_ficha(hoy, "parte_b", {"datos": datos, "guion": b})
    # en ensayo, la memoria (y la ficha) son las de ensayo/
    programa.registrar_en_memoria(memoria, hoy, b, elegida_por_b)
    memoria.guardar(hoy)

    print(
        f"✔ Parte B del {hoy} publicada en {time.monotonic() - inicio:.0f} s · "
        f"{len(b['guion'].split())} palabras"
    )
    programa.terminar(avisos + datos["errores"])


if __name__ == "__main__":
    main()
