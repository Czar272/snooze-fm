"""Colector "On this day": efemérides seleccionadas de Wikipedia en inglés.

Se pasan todas las efemérides seleccionadas del día (sin descartar ninguna, decisión
del usuario) y el guion elige cuál contar y con qué tono.
"""

import re
from datetime import date

import requests

URL = "https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/{mes:02d}/{dia:02d}"
AGENTE = {
    "User-Agent": "snooze-fm/0.1 (personal wake-up radio)"
}  # Wikimedia pide un User-Agent propio


def _limpiar(texto: str) -> str:
    texto = re.sub(r"\s*\([^()]*\b(pictured|shown|depicted)\b[^()]*\)", "", texto)
    return re.sub(r"\s+", " ", texto.replace(" ", " ")).strip()


def elegir_efemerides(datos: dict, hoy: date) -> list[dict]:
    candidatas = []
    for e in datos.get("selected", []):
        texto = _limpiar(e.get("text", ""))
        paginas = e.get("pages") or []
        if not texto:
            continue
        principal = paginas[0] if paginas else {}
        candidatas.append(
            {
                "anio": e.get("year"),
                "hace_anios": hoy.year - e["year"] if isinstance(e.get("year"), int) else None,
                "texto": texto,
                "tema": principal.get("normalizedtitle") or principal.get("title"),
                "contexto": _limpiar(principal.get("extract", ""))[:400] or None,
                "enlace": ((principal.get("content_urls") or {}).get("desktop") or {}).get("page"),
            }
        )
    return candidatas


def recolectar_efemerides(hoy: date) -> list[dict]:
    r = requests.get(URL.format(mes=hoy.month, dia=hoy.day), headers=AGENTE, timeout=20)
    r.raise_for_status()
    return elegir_efemerides(r.json(), hoy)
