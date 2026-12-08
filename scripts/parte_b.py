"""Parte B del programa (la dispara el atajo al apagar la alarma): sueño → guion →
audio de la B y de su cierre → manifiesto (parte_b_fecha = hoy), ficha y memoria.

Tiene que terminar mientras suena la parte A (~1.5 min). Si la B de hoy ya existe
(el atajo se disparó dos veces), no hace nada salvo con --forzar.

Uso:  python scripts/parte_b.py [--forzar] [--prueba] [--fecha AAAA-MM-DD]
"""

import argparse
import sys
import time
import traceback
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snooze import almacen, guion, programa  # noqa: E402
from snooze.datos import datos_parte_b  # noqa: E402
from snooze.garmin import SesionGarmin  # noqa: E402
from snooze.memoria import Memoria  # noqa: E402


def main() -> None:
    inicio = time.monotonic()
    p = argparse.ArgumentParser()
    p.add_argument("--forzar", action="store_true")
    p.add_argument("--prueba", action="store_true", help="no anotar en la memoria")
    p.add_argument("--fecha", type=date.fromisoformat)
    args = p.parse_args()
    hoy = args.fecha or programa.hoy_local()

    manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    if manifiesto.get("parte_b_fecha") == hoy.isoformat() and not args.forzar:
        print(f"La parte B del {hoy} ya está publicada; nada que hacer.")
        return

    ficha = almacen.leer_json_privado(f"fichas/{hoy.isoformat()}.json") or {}
    parte_a = ficha.get("parte_a") or {}
    texto_a = (parte_a.get("guion") or {}).get("guion", "")
    elegida = parte_a.get("cancion")

    memoria = Memoria.cargar()
    try:
        with SesionGarmin() as g:
            datos = datos_parte_b(hoy, memoria, g)
    except Exception as e:  # noqa: BLE001
        print(f"⚠ Garmin no disponible: {type(e).__name__}")
        datos = datos_parte_b(hoy, memoria, None)
        datos["errores"].append(f"garmin: {type(e).__name__}")
    print(f"Datos listos en {time.monotonic() - inicio:.0f} s · sueño disponible: {datos['sueno'].get('disponible')}")

    try:
        b = guion.generar_parte_b(datos, texto_a, elegida)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        print("⚠ Falló el guion con Claude: se usa la versión corta de respaldo.")
        b = guion.respaldo_parte_b(datos, elegida)
    print(f"Guion listo en {time.monotonic() - inicio:.0f} s")

    programa.publicar_parte_b(hoy, b["guion"])
    programa.guardar_ficha(hoy, "parte_b", {"datos": datos, "guion": b})
    if not args.prueba:
        programa.registrar_en_memoria(memoria, hoy, b)
        memoria.guardar(hoy)

    print(f"✔ Parte B del {hoy} publicada en {time.monotonic() - inicio:.0f} s · "
          f"{len(b['guion'].split())} palabras")
    if datos["errores"]:
        print(f"⚠ Colectores con error: {datos['errores']}")


if __name__ == "__main__":
    main()
