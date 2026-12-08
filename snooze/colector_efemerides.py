"""Colector "On this day": efemérides seleccionadas de Wikipedia en inglés.

Es un programa matutino alegre: se descartan las efemérides de guerras, muertes y
desastres, y se pasan varias candidatas para que el guion elija la más simpática.
"""

import re
from datetime import date

import requests

URL = "https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/{mes:02d}/{dia:02d}"
AGENTE = {"User-Agent": "snooze-fm/0.1 (personal wake-up radio)"}  # Wikimedia pide un User-Agent propio
MAX_CANDIDATAS = 6

# Raíces en inglés: basta con que aparezcan en el texto para descartar la efeméride.
SOMBRIAS = re.compile(
    r"\b(kill|dead|death|die[ds]?|war\b|wars\b|massacre|genocide|bomb|attack|assassinat|murder|"
    r"execut|terror|shoot|crash|disaster|earthquake|tsunami|famine|epidemic|riot|invasion|invade|"
    r"battle|fatal|casualt|hostage|nazi|holocaust|slave|coup)",
    re.IGNORECASE)


def _limpiar(texto: str) -> str:
    texto = re.sub(r"\s*\([^()]*\b(pictured|shown|depicted)\b[^()]*\)", "", texto)
    return re.sub(r"\s+", " ", texto.replace(" ", " ")).strip()


def elegir_efemerides(datos: dict, hoy: date) -> list[dict]:
    candidatas = []
    for e in datos.get("selected", []):
        texto = _limpiar(e.get("text", ""))
        paginas = e.get("pages") or []
        contexto = " ".join(p.get("extract", "")[:300] for p in paginas[:1])
        if not texto or SOMBRIAS.search(texto) or SOMBRIAS.search(contexto):
            continue
        principal = paginas[0] if paginas else {}
        candidatas.append({
            "anio": e.get("year"),
            "hace_anios": hoy.year - e["year"] if isinstance(e.get("year"), int) else None,
            "texto": texto,
            "tema": principal.get("normalizedtitle") or principal.get("title"),
            "contexto": _limpiar(principal.get("extract", ""))[:400] or None,
        })
    return candidatas[:MAX_CANDIDATAS]


def recolectar_efemerides(hoy: date) -> list[dict]:
    r = requests.get(URL.format(mes=hoy.month, dia=hoy.day), headers=AGENTE, timeout=20)
    r.raise_for_status()
    return elegir_efemerides(r.json(), hoy)
