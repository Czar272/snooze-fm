"""Feed de podcast privado: cada programa como un episodio (A + B + cierre en un solo
MP3) y un feed RSS en la carpeta secreta del bucket público, para suscribirse desde
Apple Podcasts ("Seguir un programa por URL"). Los audios duran 90 días en el bucket.

Se publica al final de la parte B (y de cada Rebuild); scripts/podcast.py arma los
episodios de los días anteriores y rehace el feed.
"""

import tempfile
from datetime import date, datetime
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

import requests

from snooze import almacen, programa
from snooze.config import config, url_servicio

EPISODIO = "programa.mp3"
FEED = "feed.xml"


def url_feed() -> str:
    return almacen.url_publica(FEED)


def armar_episodio(dia: date) -> str | None:
    """Une los audios del día (de su carpeta con fecha) en DIA/programa.mp3. Si la A se
    generó en la mañana (respaldo) ya va dentro de la B. Devuelve la URL o None."""
    base = f"{dia.isoformat()}/"
    hay = {x["nombre"] for x in almacen.listar_publicos(".mp3") if x["nombre"].startswith(base)}
    if base + "parte_b.mp3" not in hay:
        return None
    ficha = almacen.leer_json_privado(f"fichas/{dia.isoformat()}.json") or {}
    linea_b = (ficha.get("parte_b") or {}).get("linea") or []
    a_dentro_de_b = len(linea_b) > 1  # el respaldo de la mañana: la B trae la A
    partes = [
        n
        for n in ("parte_a.mp3", "parte_b.mp3", "salida.mp3")
        if base + n in hay and not (n == "parte_a.mp3" and a_dentro_de_b)
    ]
    with tempfile.TemporaryDirectory() as tmp:
        archivos = []
        for n in partes:
            ruta = Path(tmp) / n
            r = requests.get(almacen.url_publica(base + n), timeout=60)
            r.raise_for_status()
            ruta.write_bytes(r.content)
            archivos.append(ruta)
        destino = Path(tmp) / EPISODIO
        programa.unir_mp3(*archivos, destino=destino)
        return almacen.subir_audio(destino, base + EPISODIO)


def _item(ep: dict, ficha: dict, zona: ZoneInfo) -> str:
    dia = date.fromisoformat(ep["nombre"][:10])
    a, b = ficha.get("parte_a") or {}, ficha.get("parte_b") or {}
    cancion = a.get("cancion") or {}
    titulo = dia.strftime("%A, %B ") + str(dia.day)
    if cancion.get("titulo"):
        titulo += f" · {cancion['titulo']} — {cancion.get('artista') or ''}".rstrip(" —")
    notas = [
        (b.get("guion") or {}).get("conclusion_sueno"),
        (a.get("guion") or {}).get("por_que_cancion"),
        f"Song: {cancion['titulo']} by {cancion.get('artista')}" if cancion.get("titulo") else "",
    ]
    descripcion = " ".join(n for n in notas if n)
    publicado = datetime(dia.year, dia.month, dia.day, 6, 0, tzinfo=zona)
    return (
        "<item>"
        f"<title>{escape(titulo)}</title>"
        f"<description>{escape(descripcion)}</description>"
        f'<enclosure url="{escape(ep["url"])}" length="{ep["bytes"] or 0}" type="audio/mpeg"/>'
        f'<guid isPermaLink="false">snooze-fm-{dia.isoformat()}</guid>'
        f"<pubDate>{format_datetime(publicado)}</pubDate>"
        "</item>"
    )


def generar_feed(episodios: list[dict], fichas: dict[str, dict]) -> str:
    """El RSS (con etiquetas de iTunes) con los episodios, del más nuevo al más viejo."""
    zona = ZoneInfo(config()["zona_horaria"])
    items = "".join(
        _item(ep, fichas.get(ep["nombre"][:10]) or {}, zona)
        for ep in sorted(episodios, key=lambda e: e["nombre"], reverse=True)
    )
    base = url_servicio()  # sin SERVICIO_URL el feed sale sin portada
    portada = f'<itunes:image href="{escape(base)}/icono-512.png"/>' if base else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">'
        "<channel>"
        "<title>Snooze FM</title>"
        "<description>Cesar's private morning show.</description>"
        "<language>en-us</language>"
        "<itunes:author>Snooze FM</itunes:author>"
        "<itunes:block>Yes</itunes:block>"
        "<itunes:explicit>true</itunes:explicit>"
        f"{portada}"
        f"{items}"
        "</channel></rss>"
    )


def publicar_feed() -> str:
    episodios = almacen.listar_publicos("/" + EPISODIO)
    fechas = [e["nombre"][:10] for e in episodios]
    fichas = (
        {f["fecha"]: f for f in almacen.leer_jsons_privados("fichas", min(fechas), max(fechas))}
        if fechas
        else {}
    )
    return almacen.subir_texto_publico(FEED, generar_feed(episodios, fichas), "application/rss+xml")


def publicar_dia(dia: date) -> str | None:
    """El episodio del día y el feed actualizado. Devuelve la URL del episodio."""
    url = armar_episodio(dia)
    publicar_feed()
    return url
