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
from datetime import date, timedelta

VENTANA_MAX_DIAS = 60  # nunca bloquear una canción más de esto
DIAS_SIN_REPETIR_ARTISTA = 3
CANDIDATAS = 8


def url(video_id: str) -> str:
    return f"https://music.youtube.com/watch?v={video_id}"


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
            }
        )
    return canciones


def ventana_dias(total: int) -> int:
    """Una canción no vuelve hasta que haya sonado ~la mitad de la playlist (máx. 60 días)."""
    return max(1, min(VENTANA_MAX_DIAS, total // 2))


def candidatas(canciones: list[dict], memoria, hoy: date, n: int = CANDIDATAS) -> list[dict]:
    votos = memoria.votos()
    canciones = [
        {**c, "favorita": votos.get(c["id"]) == "favorita"}
        for c in canciones
        if votos.get(c["id"]) != "down"
    ]  # 👎: no vuelve a sonar
    ventana = ventana_dias(len(canciones))
    ultima = {}  # última vez que sonó cada canción dentro de la ventana (sin contar hoy)
    for e in memoria.recientes("canciones", ventana, hoy):
        ultima[e["id"]] = max(ultima.get(e["id"], ""), e["fecha"])

    def bloqueada(c: dict) -> bool:
        if c["id"] not in ultima:
            return False
        dias = ventana // 2 if c["favorita"] else ventana  # ⭐: vuelve en la mitad del tiempo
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

    libres = sorted(libres, key=lambda c: c["id"])  # orden estable antes de barajar
    random.Random(f"snooze-fm-cancion-{hoy.isoformat()}").shuffle(libres)
    return libres[:n]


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
