"""Elección de la canción del día desde la playlist "Wake up" (pública, se lee sin login).

El código hace el filtro duro y el guion (Claude) elige el ánimo:
  1. Se descartan las no disponibles, las que sonaron en la ventana reciente y los
     artistas de los últimos días.
  2. Se barajan con la fecha como semilla y se pasan `n` candidatas al guion, que elige
     la que mejor cuadre con el día (clima, lunes/domingo, metas). Si el guion falla,
     suena la primera (`respaldo`).

La playlist se identifica por su ID (config.yaml), no por el nombre: si se recrea con el
mismo nombre, cambia el ID y hay que actualizarlo.
"""

import random
import re
from datetime import date, timedelta

import requests

VENTANA_MAX_DIAS = 60  # nunca bloquear una canción más de esto
DIAS_SIN_REPETIR_ARTISTA = 3
CANDIDATAS = 8
# Cuánto más se recomienda según el voto (sin voto = 1; 👎 no vuelve a sonar): pesa en el
# orden al azar de las candidatas y acorta la ventana sin repetir en la misma proporción.
PESOS = {"favorita": 2.0, "up": 1.5}
CANDIDATAS_CON_PEDIDO = 15  # con un pedido de mood, más opciones para elegir
PEDIDAS = 3


def url(video_id: str) -> str:
    return f"https://music.youtube.com/watch?v={video_id}"


def _norm(texto: str | None) -> str:
    return (texto or "").casefold().strip()


def apple_id(titulo: str, artista: str) -> str | None:
    """ID de la canción en Apple Music (búsqueda pública de iTunes): el primer resultado
    cuyo título y artista coinciden exactamente (sin mayúsculas ni espacios sobrantes).
    None si no hay o si falla la red."""
    try:
        r = requests.get(
            "https://itunes.apple.com/search",
            params={
                "term": f"{titulo} {artista}",
                "entity": "song",
                "country": "gt",
                "limit": 5,
            },
            timeout=10,
        )
        r.raise_for_status()
        for x in r.json().get("results") or []:
            if _norm(x.get("trackName")) == _norm(titulo) and _norm(x.get("artistName")) == _norm(
                artista
            ):
                return str(x["trackId"])
    except (requests.RequestException, ValueError, KeyError):
        pass
    return None


def portada(thumbnails: list[dict] | None) -> str | None:
    """La portada cuadrada de YouTube Music, en tamaño grande (vienen de 60 y 120 px)."""
    if not thumbnails:
        return None
    return re.sub(r"=w\d+-h\d+", "=w544-h544", thumbnails[-1].get("url") or "") or None


def normalizar(tracks: list[dict]) -> list[dict]:
    """Pistas de ytmusicapi → canciones simples; descarta las no disponibles."""
    canciones = []
    for t in tracks:
        if not t.get("videoId") or t.get("isAvailable") is False:
            continue
        canciones.append(
            {
                "id": t["videoId"],
                "titulo": t.get("title"),
                "artista": ", ".join(a.get("name", "") for a in (t.get("artists") or [])) or None,
                "album": (t.get("album") or {}).get("name"),
                "duracion_s": t.get("duration_seconds"),
                "portada": portada(t.get("thumbnails")),
            }
        )
    return canciones


def ventana_dias(total: int) -> int:
    """Una canción no vuelve hasta que haya sonado ~la mitad de la playlist (máx. 60 días)."""
    return max(1, min(VENTANA_MAX_DIAS, total // 2))


def candidatas(canciones: list[dict], memoria, hoy: date, n: int = CANDIDATAS) -> list[dict]:
    votos = memoria.votos()
    canciones = [
        {**c, "favorita": votos.get(c["id"]) == "favorita", "me_gusta": votos.get(c["id"]) == "up"}
        for c in canciones
        if votos.get(c["id"]) != "down"
    ]  # 👎: no vuelve a sonar

    def peso(c: dict) -> float:
        return PESOS.get(votos.get(c["id"], ""), 1.0)

    ventana = ventana_dias(len(canciones))
    ultima = {}  # última vez que sonó cada canción dentro de la ventana (sin contar hoy)
    for e in memoria.recientes("canciones", ventana, hoy):
        ultima[e["id"]] = max(ultima.get(e["id"], ""), e["fecha"])

    def bloqueada(c: dict) -> bool:
        if c["id"] not in ultima:
            return False
        dias = round(ventana / peso(c))  # ⭐ vuelve en la mitad del tiempo, 👍 en 2/3
        return ultima[c["id"]] >= (hoy - timedelta(days=dias)).isoformat()

    ids_recientes = {c["id"] for c in canciones if bloqueada(c)}
    artistas_recientes = {
        e.get("artista") for e in memoria.recientes("canciones", DIAS_SIN_REPETIR_ARTISTA, hoy)
    }

    libres = [
        c
        for c in canciones
        if c["id"] not in ids_recientes and c["artista"] not in artistas_recientes
    ]
    if not libres:  # playlist muy chica: relajar el artista
        libres = [c for c in canciones if c["id"] not in ids_recientes]
    if not libres and not canciones:
        return []
    if not libres:  # todas sonaron: las que hace más tiempo no suenan
        libres = sorted(canciones, key=lambda c: memoria.ultima_vez("canciones", c["id"]) or "")[:n]

    # Orden al azar con pesos (Efraimidis-Spirakis), determinista por fecha: una canción
    # con peso 2 tiene el doble de chance de quedar entre las primeras.
    azar = random.Random(f"snooze-fm-cancion-{hoy.isoformat()}")
    libres = sorted(libres, key=lambda c: c["id"])  # orden estable antes de sortear
    claves = {c["id"]: azar.random() ** (1 / peso(c)) for c in libres}
    return sorted(libres, key=lambda c: claves[c["id"]], reverse=True)[:n]


def coincide(c: dict, pedido: str) -> bool:
    """¿La canción es lo que se pidió? El título o el artista aparece como palabras
    completas en el pedido, o el pedido (4+ letras) aparece en el título o el artista."""
    p = pedido.lower().strip()
    for campo in (c.get("titulo"), c.get("artista")):
        x = (campo or "").lower().strip()
        if len(x) >= 3 and re.search(rf"(?<!\w){re.escape(x)}(?!\w)", p):
            return True
        if len(p) >= 4 and re.search(rf"(?<!\w){re.escape(p)}(?!\w)", x):
            return True
    return False


def con_pedido(cands: list[dict], canciones: list[dict], pedido: str | None, memoria, buscar=None):
    """Pone primero hasta 3 canciones que coinciden con el pedido (marcadas "pedida"),
    sin importar si sonaron hace poco. Si la playlist no tiene ninguna, se buscan en
    YouTube Music (`buscar`, marcadas además "fuera_de_playlist"); el guion decide si de
    verdad son lo pedido. Un pedido de mood no coincide con nada: lo resuelve el guion."""
    if not pedido:
        return cands
    votos = memoria.votos()
    pedidas = [
        {**c, "favorita": votos.get(c["id"]) == "favorita", "pedida": True}
        for c in canciones
        if votos.get(c["id"]) != "down" and coincide(c, pedido)
    ][:PEDIDAS]
    if not pedidas and buscar is not None:
        try:
            encontradas = buscar(pedido)
        except Exception as e:  # noqa: BLE001 — sin búsqueda, se elige de la playlist
            print(f"⚠ No se pudo buscar el pedido ({type(e).__name__})")
            encontradas = []
        vistas: set[tuple] = set()  # la búsqueda trae la misma canción de varios álbumes
        pedidas = []
        for c in encontradas:
            clave = ((c.get("titulo") or "").lower(), (c.get("artista") or "").lower())
            if votos.get(c["id"]) != "down" and clave not in vistas:
                vistas.add(clave)
                pedidas.append({**c, "pedida": True, "fuera_de_playlist": True})
        pedidas = pedidas[:PEDIDAS]
    ids = {c["id"] for c in pedidas}
    return pedidas + [c for c in cands if c["id"] not in ids]


def buscar(texto: str, limite: int = 5) -> list[dict]:
    """Canciones de YouTube Music para un texto (sin login)."""
    from ytmusicapi import YTMusic

    return normalizar(YTMusic().search(texto, filter="songs", limit=limite))


def respaldo(cands: list[dict]) -> dict | None:
    return cands[0] if cands else None


def cargar_playlist(playlist_id: str) -> list[dict]:
    from ytmusicapi import YTMusic

    return normalizar(YTMusic().get_playlist(playlist_id, limit=None).get("tracks") or [])


def registrar(memoria, hoy: date, cancion: dict) -> None:
    memoria.registrar(
        "canciones",
        hoy,
        {"id": cancion["id"], "titulo": cancion["titulo"], "artista": cancion["artista"]},
    )
