"""Ensamblado del programa: voz, audios, manifiesto para el atajo, ficha del día y memoria.

Archivos en el bucket público (carpeta secreta, sin caché), con nombre fijo para el atajo:
  parte_a.mp3, parte_b.mp3, salida.mp3 (cierre de la B, suena encima de la canción)
  hoy.json  → manifiesto: fecha, URLs de los audios, canción; `parte_b` vacío hasta que
              la Action de la mañana la genere (el atajo espera a que tenga la fecha de hoy).
Copias con fecha (AAAA-MM-DD/...) para el historial; el bucket las borra a los 90 días.
En el bucket privado: fichas/AAAA-MM-DD.json con datos, guion y lo usado (para la app futura).
"""

import re
import tempfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from snooze import almacen, cancion
from snooze.config import config
from snooze.voz import sintetizar, voz_del_dia

MANIFIESTO = "hoy.json"


def hoy_local() -> date:
    """La fecha en Guatemala (las Actions corren en UTC)."""
    return datetime.now(ZoneInfo(config()["zona_horaria"])).date()


def dividir_salida(texto: str, frases_salida: int = 2) -> tuple[str, str]:
    """Separa el cierre (últimas frases) que suena encima de la canción."""
    frases = re.split(r"(?<=[.!?])\s+", texto.strip())
    n = min(frases_salida, max(len(frases) - 1, 0))
    if n == 0:
        return texto.strip(), ""
    return " ".join(frases[:-n]), " ".join(frases[-n:])


def sintetizar_con_respaldo(texto: str, dia: date, destino: Path) -> str:
    """Sintetiza con la voz del día; si falla, con la voz de respaldo. Devuelve la voz usada."""
    c = config()["voz"]
    voz = voz_del_dia(dia, c["opciones"])
    try:
        sintetizar(texto, voz, destino)
        return voz
    except Exception:  # noqa: BLE001 — voz no disponible, cuota, etc.
        if voz == c["respaldo"]:
            raise
        sintetizar(texto, c["respaldo"], destino)
        return c["respaldo"]


def _subir(origen: Path, nombre: str, dia: date) -> str:
    almacen.subir_audio(origen, f"{dia.isoformat()}/{nombre}")  # copia para el historial
    return almacen.subir_audio(origen, nombre)


def publicar_parte_a(dia: date, guion_a: str, elegida: dict | None) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / "parte_a.mp3"
        voz = sintetizar_con_respaldo(guion_a, dia, mp3)
        url_a = _subir(mp3, "parte_a.mp3", dia)
    manifiesto = {
        "fecha": dia.isoformat(),
        "voz": voz,
        "parte_a": url_a,
        "parte_b": None,
        "salida": None,
        "parte_b_fecha": None,
        "cancion": None
        if elegida is None
        else {
            "titulo": elegida["titulo"],
            "artista": elegida["artista"],
            "url": cancion.url(elegida["id"]),
        },
    }
    almacen.subir_json_publico(MANIFIESTO, manifiesto)
    return manifiesto


def publicar_parte_b(dia: date, guion_b: str) -> dict:
    """Sube la B y su cierre y marca el manifiesto como listo para hoy."""
    principal, salida = dividir_salida(guion_b)
    manifiesto = almacen.leer_json_publico(MANIFIESTO) or {"fecha": dia.isoformat()}
    with tempfile.TemporaryDirectory() as tmp:
        mp3_b, mp3_s = Path(tmp) / "parte_b.mp3", Path(tmp) / "salida.mp3"
        sintetizar_con_respaldo(principal, dia, mp3_b)
        manifiesto["parte_b"] = _subir(mp3_b, "parte_b.mp3", dia)
        if salida:
            sintetizar_con_respaldo(salida, dia, mp3_s)
            manifiesto["salida"] = _subir(mp3_s, "salida.mp3", dia)
    manifiesto["parte_b_fecha"] = dia.isoformat()
    almacen.subir_json_publico(MANIFIESTO, manifiesto)
    return manifiesto


def guardar_ficha(dia: date, seccion: str, contenido: dict) -> None:
    """Agrega una sección (parte_a / parte_b) a la ficha del día en el bucket privado."""
    ruta = f"fichas/{dia.isoformat()}.json"
    ficha = almacen.leer_json_privado(ruta) or {"fecha": dia.isoformat()}
    ficha[seccion] = contenido
    almacen.escribir_json_privado(ruta, ficha)


def registrar_en_memoria(
    memoria, dia: date, guion: dict, elegida: dict | None = None, palabra: dict | None = None
) -> None:
    for chiste in guion.get("chistes") or []:
        memoria.registrar("chistes", dia, {"texto": chiste})
    if guion.get("dato_curioso"):
        memoria.registrar("datos_curiosos", dia, {"texto": guion["dato_curioso"]})
    if guion.get("efemeride"):
        memoria.registrar("efemerides", dia, {"texto": guion["efemeride"]})
    if elegida:
        cancion.registrar(memoria, dia, elegida)
    if palabra:
        memoria.registrar("palabras", dia, {"id": palabra["palabra"], "texto": palabra["palabra"]})
