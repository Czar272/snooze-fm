"""Junta los datos de cada parte del programa. Si un colector falla, el programa sale igual:
ese dato queda en None y el error se anota en `errores` (la locutora lo omite)."""

import random
import re
from datetime import date

from snooze import cancion
from snooze.ajustes import metas
from snooze.colector_calendario import recolectar_calendario, urls_desde
from snooze.colector_clima import recolectar_clima
from snooze.colector_efemerides import recolectar_efemerides
from snooze.colector_garmin import recolectar_parte_a as garmin_parte_a
from snooze.colector_garmin import recolectar_sueno
from snooze.colector_palabra import recolectar_palabra
from snooze.config import config, requerida
from snooze.memoria import Memoria

DIAS_RECIENTES_CHISTES = 30
DATOS_CURIOSOS_POR_SEMANA = 2


def describir_error(e: Exception) -> str:
    """Tipo y mensaje corto del error, sin URLs (las del calendario son secretas)."""
    mensaje = re.sub(r"\S+://\S+", "<url>", str(e)).strip()
    return f"{type(e).__name__}: {mensaje[:160]}" if mensaje else type(e).__name__


def _intentar(nombre: str, errores: list, funcion, *args):
    try:
        return funcion(*args)
    except Exception as e:  # noqa: BLE001 — un colector caído no tumba el programa
        errores.append(f"{nombre}: {describir_error(e)}")
        return None


def dato_curioso_permitido(memoria: Memoria, hoy: date) -> bool:
    """Como mucho 2 por semana, en días al azar (semilla = fecha)."""
    if len(memoria.recientes("datos_curiosos", 7, hoy)) >= DATOS_CURIOSOS_POR_SEMANA:
        return False
    return random.Random(f"snooze-fm-dato-{hoy.isoformat()}").random() < 0.3


def edicion(hoy: date) -> str:
    """monday = resumen de la semana que cerró; sunday = último día de la semana y vista previa."""
    return {0: "monday", 6: "sunday"}.get(hoy.weekday(), "regular")


def recientes_para_guion(memoria: Memoria, hoy: date) -> dict:
    return {
        "recent_jokes": [
            e["texto"] for e in memoria.recientes("chistes", DIAS_RECIENTES_CHISTES, hoy)
        ],
        "recent_facts": [e["texto"] for e in memoria.recientes("datos_curiosos", 365, hoy)],
        "dato_curioso_permitido": dato_curioso_permitido(memoria, hoy),
    }


def _hora_texto(h: int) -> str:
    return f"{h % 12 or 12} {'a.m.' if h < 12 else 'p.m.'}"


def sugerencia_ejercicio(clima: dict | None, calendario: dict | None) -> dict | None:
    """El mejor momento de hoy para moverse afuera: la hora mejor puntuada por el clima
    que no choca con un evento del calendario, y una alternativa. Si llueve todo el día,
    sugiere hacerlo bajo techo."""
    ej = (clima or {}).get("ejercicio")
    if not ej:
        return None
    if ej.get("interior"):
        return {"interior": True}
    ocupadas = set()
    for e in (calendario or {}).get("hoy") or []:
        if e.get("todo_el_dia") or not e.get("inicio"):
            continue
        ini = int(e["inicio"][:2])
        fin = int(e["fin"][:2]) + (1 if e["fin"][3:] != "00" else 0) if e.get("fin") else ini + 1
        ocupadas.update(range(ini, max(fin, ini + 1)))
    libres = [h for h in ej["mejores"] if h["hora"] not in ocupadas]
    if not libres:
        return None
    mejor = libres[0]
    salida = {
        "interior": False,
        "hora": _hora_texto(mejor["hora"]),
        "temp": mejor["temp"],
        "prob_lluvia": mejor["prob_lluvia"],
        "uv": mejor["uv"],
        "motivos": mejor["motivos"],
    }
    otra = next((h for h in libres[1:] if abs(h["hora"] - mejor["hora"]) >= 3), None)
    if otra:
        salida["alternativa"] = _hora_texto(otra["hora"])
    return salida


def para_guion(preferencias: dict | None) -> dict:
    """Lo de las preferencias que le sirve al guion (la voz no: esa la pone el audio)."""
    p = preferencias or {}
    salida = {"temas": p.get("temas") or [], "pedido_cancion": p.get("cancion")}
    return {k: v for k, v in salida.items() if v}


def datos_parte_a(
    hoy: date, memoria: Memoria, sesion_garmin=None, preferencias: dict | None = None
) -> dict:
    cfg, errores = config(), []
    pedido = (preferencias or {}).get("cancion")
    garmin = None
    if sesion_garmin is not None:
        garmin = _intentar("garmin", errores, garmin_parte_a, sesion_garmin.api, hoy, metas())
    canciones = (
        _intentar("playlist", errores, cancion.cargar_playlist, cfg["musica"]["playlist_id"]) or []
    )
    datos = {
        "fecha": hoy.isoformat(),
        "dia_semana": hoy.strftime("%A"),
        "edicion": edicion(hoy),
        "garmin": garmin,
        "clima": _intentar("clima", errores, recolectar_clima, cfg),
        "calendario": _intentar(
            "calendario",
            errores,
            lambda: recolectar_calendario(
                urls_desde(requerida("ICAL_URLS")), hoy, cfg["zona_horaria"]
            ),
        ),
        "on_this_day": _intentar("efemerides", errores, recolectar_efemerides, hoy),
        "palabra_del_dia": _intentar("palabra", errores, recolectar_palabra, hoy),
        "candidatas_cancion": _intentar(
            "candidatas",
            errores,
            lambda: cancion.con_pedido(
                cancion.candidatas(
                    canciones,
                    memoria,
                    hoy,
                    cancion.CANDIDATAS_CON_PEDIDO if pedido else cancion.CANDIDATAS,
                ),
                canciones,
                pedido,
                memoria,
                cancion.buscar,
            ),
        )
        or [],
        "preferencias": para_guion(preferencias),
        **recientes_para_guion(memoria, hoy),
        "errores": errores,
    }
    datos["sugerencia_ejercicio"] = sugerencia_ejercicio(datos["clima"], datos["calendario"])
    return datos


def datos_parte_b(hoy: date, memoria: Memoria, sesion_garmin=None) -> dict:
    errores, sueno = [], None
    if sesion_garmin is not None:
        sueno = _intentar("sueno", errores, recolectar_sueno, sesion_garmin.api, hoy, metas())
    return {
        "fecha": hoy.isoformat(),
        "sueno": sueno or {"disponible": False},
        **recientes_para_guion(memoria, hoy),
        "errores": errores,
    }
