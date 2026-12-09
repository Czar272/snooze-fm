"""Fase 0 — prueba de ytmusicapi (autenticación por navegador).

El OAuth de ytmusicapi está roto desde 2025; se usan las cookies del navegador.

Primera vez:
  1. En Chrome/Edge, con sesión iniciada, abre music.youtube.com → F12 → pestaña Red
     (Network) → filtra "browse" → navega a Biblioteca → clic derecho en una petición
     POST "browse" → Copiar → Copiar encabezados de solicitud (Copy request headers).
     Pégalos en secrets/ytmusic_headers.txt
     Si no aparece esa opción: Copiar → "Copiar como cURL (bash)" también sirve.
     (No cierres sesión en ese navegador: cerrar sesión invalida las cookies.)
  2. Corre este script: crea secrets/ytmusic_browser.json y BORRA el .txt.
Después usa solo secrets/ytmusic_browser.json (secrets/ está ignorado por git).

Luego lista tus playlists, busca "Wake Up" y muestra sus canciones.
Las respuestas completas quedan en out/ytmusic/.

Uso:  python scripts/prueba_ytmusic.py ["Nombre de playlist"]
"""

import json
import shlex
import sys
from pathlib import Path

try:
    from ytmusicapi import YTMusic, setup
except ImportError:
    sys.exit("Falta la librería. Corre: uv sync")

RAIZ = Path(__file__).resolve().parent.parent
HEADERS_TXT = RAIZ / "secrets" / "ytmusic_headers.txt"
AUTH_JSON = RAIZ / "secrets" / "ytmusic_browser.json"
OUT_DIR = RAIZ / "out" / "ytmusic"


def guardar(nombre: str, datos) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{nombre}.json").write_text(
        json.dumps(datos, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )


def curl_a_encabezados(texto: str) -> str:
    """Convierte 'Copiar como cURL (bash)' de Chrome en líneas 'nombre: valor'."""
    partes = shlex.split(texto.replace("\\\n", " "))
    lineas = []
    for i, p in enumerate(partes[:-1]):
        if p in ("-H", "--header"):
            lineas.append(partes[i + 1])
        elif p in ("-b", "--cookie"):
            lineas.append(f"cookie: {partes[i + 1]}")
    return "\n".join(lineas)


def conectar() -> YTMusic:
    if HEADERS_TXT.exists():
        texto = HEADERS_TXT.read_text(encoding="utf-8").strip()
        if texto.startswith("curl"):
            if "^" in texto:
                sys.exit(
                    "Ese es el formato cURL (cmd). Copia de nuevo con 'Copiar como cURL (bash)'."
                )
            texto = curl_a_encabezados(texto)
        setup(filepath=str(AUTH_JSON), headers_raw=texto)
        HEADERS_TXT.unlink()  # contiene cookies en claro: no dejarlo tirado
        print(f"✔ Credenciales creadas en {AUTH_JSON} (se borró {HEADERS_TXT.name})")
    if not AUTH_JSON.exists():
        sys.exit(f"No hay credenciales. Pega los encabezados en {HEADERS_TXT} y vuelve a correr.")
    return YTMusic(str(AUTH_JSON))


def main() -> None:
    nombre = sys.argv[1] if len(sys.argv) > 1 else "Wake Up"
    yt = conectar()

    playlists = yt.get_library_playlists(limit=None)
    guardar("playlists", playlists)
    print(f"\n=== Tus playlists ({len(playlists)}) ===")
    for p in playlists:
        print(f"  {p.get('title')}  ·  {p.get('count')} canciones  ·  {p.get('playlistId')}")

    elegida = next(
        (p for p in playlists if (p.get("title") or "").strip().lower() == nombre.lower()), None
    )
    if not elegida:
        print(f'\n⚠ No existe la playlist "{nombre}". Créala en YouTube Music y vuelve a correr.')
        return

    detalle = yt.get_playlist(elegida["playlistId"], limit=None)
    guardar("playlist_wake_up", detalle)
    canciones = detalle.get("tracks") or []
    print(f'\n=== "{nombre}" ({len(canciones)} canciones) ===')
    for c in canciones:
        artistas = ", ".join(a.get("name", "") for a in (c.get("artists") or []))
        print(
            f"  {c.get('title')} — {artistas}  ({c.get('duration')})  "
            f"https://music.youtube.com/watch?v={c.get('videoId')}"
        )
    print(f"\nRespuestas completas en: {OUT_DIR}")


if __name__ == "__main__":
    main()
