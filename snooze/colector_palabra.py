"""Colector de la palabra del día: RSS de Merriam-Webster (Word of the Day).

Trae la palabra, pronunciación, categoría gramatical, definición corta, un ejemplo y el
"Did you know?" (origen), para que la locutora la presente con sus propias palabras.
"""

import html
import re
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime

import requests

URL = "https://www.merriam-webster.com/wotd/feed/rss2"
AGENTE = {"User-Agent": "snooze-fm/0.1 (personal wake-up radio)"}
NS_MW = "{https://www.merriam-webster.com/word-of-the-day}"


def _texto_plano(fragmento: str) -> str:
    sin_etiquetas = re.sub(r"<[^>]+>", " ", fragmento)
    return re.sub(r"\s+", " ", html.unescape(sin_etiquetas)).strip()


def _recortar(texto: str, maximo: int = 600) -> str:
    """Recorta en el último fin de oración antes de `maximo` caracteres."""
    texto = texto.strip()
    if len(texto) <= maximo:
        return texto
    corte = max(texto.rfind(". ", 0, maximo), texto.rfind(".”", 0, maximo))
    return texto[: corte + 1] if corte > 0 else texto[:maximo]


def _item_de_hoy(items: list[ET.Element], hoy: date) -> ET.Element | None:
    for it in items:
        try:
            if parsedate_to_datetime(it.findtext("pubDate") or "").date() == hoy:
                return it
        except (TypeError, ValueError):
            continue
    return items[0] if items else None


def resumir_palabra(rss: bytes, hoy: date) -> dict | None:
    items = ET.fromstring(rss).findall("./channel/item")
    it = _item_de_hoy(items, hoy)
    if it is None:
        return None
    descripcion = it.findtext("description") or ""
    texto = _texto_plano(descripcion)

    pron = re.search(r"\\([^\\]+)\\", texto)
    categoria = re.search(r"<em>\s*([a-z ]+?)\s*</em>\s*<br", descripcion)
    ejemplo = re.search(r"//\s*(.+?)(?=\s*//|\s*See the entry|$)", texto)
    origen = re.search(r"Did you know\?\s*(.+)$", texto)
    return {
        "palabra": _texto_plano(it.findtext("title") or ""),
        "pronunciacion": pron.group(1).strip() if pron else None,
        "categoria": categoria.group(1) if categoria else None,
        "definicion": _texto_plano(it.findtext(f"{NS_MW}shortdef") or "") or None,
        "ejemplo": ejemplo.group(1).strip() if ejemplo else None,
        "origen": _recortar(origen.group(1)) if origen else None,
        "fecha": parsedate_to_datetime(it.findtext("pubDate")).date().isoformat(),
        "enlace": (it.findtext("link") or "").strip() or None,
    }


def recolectar_palabra(hoy: date) -> dict | None:
    r = requests.get(URL, headers=AGENTE, timeout=20)
    r.raise_for_status()
    return resumir_palabra(r.content, hoy)
