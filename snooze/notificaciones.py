"""Notificaciones push (Web Push) a la app instalada en el iPhone.

La app se suscribe desde Studio (iOS 16.4+, abierta desde la pantalla de inicio) y la
suscripción se guarda en el bucket privado (`ajustes/suscripciones.json`). Para mandar
hace falta la llave privada VAPID (secreto VAPID_PRIVATE_KEY); la pública está en
config.yaml y la app la usa al suscribirse.

Uso principal: al terminar la canción de la mañana, "¿Te gustó?" con un toque que abre
la app directo en los votos (scripts/avisar_cancion.py, desde el workflow de la parte B).
"""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from snooze.config import config, requerida

RUTA = "ajustes/suscripciones.json"


def _almacen():
    from snooze import almacen  # import tardío: los tests no necesitan Google Cloud

    return almacen


def publica() -> str:
    return config()["notificaciones"]["vapid_publica"]


def leer(almacen=None) -> tuple[list[dict], int]:
    almacen = almacen or _almacen()
    datos, version = almacen.leer_json_privado_con_version(RUTA)
    return (datos or {}).get("suscripciones") or [], version


def _escribir(cambiar, almacen=None) -> list[dict]:
    """Lee, cambia y guarda la lista de suscripciones (escritura condicional, 2 intentos)."""
    almacen = almacen or _almacen()
    for _ in range(2):
        subs, version = leer(almacen)
        nuevas = cambiar(list(subs))
        try:
            almacen.escribir_json_privado(RUTA, {"suscripciones": nuevas}, si_version=version)
            return nuevas
        except almacen.ConflictoDeVersion:
            continue
    raise RuntimeError("Las suscripciones cambiaron mientras se guardaban; intenta de nuevo")


def suscribir(sub: dict, almacen=None) -> int:
    """Guarda (o renueva) una suscripción; devuelve cuántas hay."""
    ahora = datetime.now(ZoneInfo(config()["zona_horaria"])).isoformat(timespec="seconds")
    limpia = {"endpoint": sub["endpoint"], "keys": sub["keys"], "creada": ahora}
    return len(
        _escribir(
            lambda subs: [s for s in subs if s["endpoint"] != sub["endpoint"]] + [limpia], almacen
        )
    )


def enviar(titulo: str, cuerpo: str, url: str = "/", almacen=None, push=None) -> dict:
    """Manda la notificación a todas las suscripciones. Las que el servicio da por
    vencidas (404/410) se borran. Devuelve cuántas salieron y cuántas fallaron."""
    if push is None:
        from pywebpush import WebPushException, webpush

        push = webpush
    else:
        WebPushException = Exception  # noqa: N806 — en los tests, cualquier error

    subs, _ = leer(almacen)
    datos = json.dumps({"titulo": titulo, "cuerpo": cuerpo, "url": url})
    enviadas, vencidas, fallidas = 0, [], 0
    for s in subs:
        try:
            push(
                subscription_info={"endpoint": s["endpoint"], "keys": s["keys"]},
                data=datos,
                vapid_private_key=requerida("VAPID_PRIVATE_KEY"),
                vapid_claims={"sub": config()["notificaciones"]["contacto"]},
                ttl=3600,
            )
            enviadas += 1
        except WebPushException as e:
            codigo = getattr(getattr(e, "response", None), "status_code", None)
            if codigo in (404, 410):
                vencidas.append(s["endpoint"])
            else:
                fallidas += 1
                print(f"⚠ No se pudo mandar una notificación ({codigo or type(e).__name__})")
    if vencidas:
        _escribir(lambda subs: [s for s in subs if s["endpoint"] not in vencidas], almacen)
    return {"enviadas": enviadas, "fallidas": fallidas, "vencidas": len(vencidas)}


def momento_de_avisar(
    inicio: float, ahora: float, dur_a: float, dur_b: float, dur_cancion: float, margen=20
) -> float:
    """Cuándo termina la canción, en el mismo reloj que `inicio`/`ahora` (segundos).

    El atajo arranca la A al disparar la B (`inicio`); la B suena cuando termina la A o
    cuando está lista, lo que pase después; el cierre suena encima del inicio de la
    canción, así que no suma."""
    return inicio + max(dur_a, ahora - inicio) + dur_b + dur_cancion + margen
