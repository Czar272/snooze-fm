"""Colector de calendario: calendarios de iCloud publicados (enlace público, solo lectura).

Los enlaces van en el secreto ICAL_URLS (separados por comas; webcal:// o https://).
Devuelve los eventos de hoy y los próximos días hasta el domingo (el domingo, la semana
siguiente completa, para la edición de domingo). Expande eventos repetidos.

Solo se pasan título, calendario, hora y lugar: nunca notas/descripciones.
Si un calendario falla, se sigue con los demás y se anota en `errores`.
"""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import icalendar
import recurring_ical_events
import requests

AGENTE = {"User-Agent": "snooze-fm/0.1 (personal wake-up radio)"}


def urls_desde(valor: str) -> list[str]:
    return [u.strip().replace("webcal://", "https://", 1) for u in valor.split(",") if u.strip()]


def rango_proximos(hoy: date) -> tuple[date, date]:
    """De mañana al domingo; si hoy es domingo, toda la semana siguiente (lunes a domingo)."""
    manana = hoy + timedelta(days=1)
    fin = hoy + timedelta(days=7) if hoy.weekday() == 6 else hoy + timedelta(days=6 - hoy.weekday())
    return manana, fin


def _a_local(valor, zona: ZoneInfo):
    """date (todo el día) se queda igual; datetime con zona → local; sin zona = ya es local."""
    if isinstance(valor, datetime):
        return valor.astimezone(zona) if valor.tzinfo else valor.replace(tzinfo=zona)
    return valor


def _evento(componente, calendario: str, zona: ZoneInfo) -> dict:
    inicio = _a_local(componente.get("DTSTART").dt, zona)
    fin_prop = componente.get("DTEND")
    fin = _a_local(fin_prop.dt, zona) if fin_prop else None
    todo_el_dia = not isinstance(inicio, datetime)
    dia = inicio if todo_el_dia else inicio.date()
    return {
        "dia": dia.isoformat(),
        "dia_semana": dia.strftime("%A"),  # en inglés, como lo dirá la locutora
        "inicio": None if todo_el_dia else inicio.strftime("%H:%M"),
        "fin": None if todo_el_dia or fin is None else fin.strftime("%H:%M"),
        "todo_el_dia": todo_el_dia,
        "titulo": str(componente.get("SUMMARY", "")).strip() or "(sin título)",
        "lugar": str(componente.get("LOCATION", "")).strip() or None,
        "calendario": calendario,
    }


def eventos_entre(
    ics: bytes, desde: date, hasta: date, zona: ZoneInfo, nombre_respaldo: str
) -> list[dict]:
    """Eventos (con repeticiones expandidas) que ocurren de `desde` a `hasta`, ambos incluidos."""
    cal = icalendar.Calendar.from_ical(ics)
    nombre = str(cal.get("X-WR-CALNAME", "")).strip() or nombre_respaldo
    inicio = datetime.combine(desde, time.min, zona)
    fin = datetime.combine(hasta + timedelta(days=1), time.min, zona)
    eventos = [
        _evento(c, nombre, zona)
        for c in recurring_ical_events.of(cal).between(inicio, fin)
        if str(c.get("STATUS", "")).upper() != "CANCELLED"
    ]
    # un evento de varios días que empezó antes cuenta desde `desde`
    for e in eventos:
        if e["dia"] < desde.isoformat():
            e["dia"], e["dia_semana"] = desde.isoformat(), desde.strftime("%A")
            e["empezo_antes"] = True
    return eventos


def _orden(e: dict):
    return (e["dia"], not e["todo_el_dia"], e["inicio"] or "", e["titulo"])


def agrupar(eventos: list[dict], hoy: date) -> dict:
    eventos = sorted(eventos, key=_orden)
    return {
        "hoy": [e for e in eventos if e["dia"] == hoy.isoformat()],
        "proximos": [e for e in eventos if e["dia"] > hoy.isoformat()],
    }


def recolectar_calendario(urls: list[str], hoy: date, zona_horaria: str) -> dict:
    zona = ZoneInfo(zona_horaria)
    _, hasta = rango_proximos(hoy)
    eventos, errores = [], []
    for i, url in enumerate(urls, start=1):
        respaldo = f"calendario {i}"
        try:
            r = requests.get(url, headers=AGENTE, timeout=30)
            r.raise_for_status()
            eventos += eventos_entre(r.content, hoy, hasta, zona, respaldo)
        except Exception as e:  # noqa: BLE001 — un calendario caído no tumba el programa
            # sin str(e): el mensaje de requests incluye la URL secreta
            estado = getattr(getattr(e, "response", None), "status_code", None)
            errores.append(f"{respaldo}: {type(e).__name__}" + (f" {estado}" if estado else ""))
    return {**agrupar(eventos, hoy), "hasta": hasta.isoformat(), "errores": errores}
