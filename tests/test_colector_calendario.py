from datetime import date
from zoneinfo import ZoneInfo

from snooze.colector_calendario import agrupar, eventos_entre, rango_proximos, urls_desde

ZONA = ZoneInfo("America/Guatemala")
HOY = date(2026, 12, 9)  # miércoles

ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//test//EN
X-WR-CALNAME:Home
BEGIN:VEVENT
UID:1
SUMMARY:Dentist
LOCATION:Zona 10
DTSTART:20261209T150000Z
DTEND:20261209T160000Z
END:VEVENT
BEGIN:VEVENT
UID:2
SUMMARY:Mom's birthday
DTSTART;VALUE=DATE:20261211
DTEND;VALUE=DATE:20261212
END:VEVENT
BEGIN:VEVENT
UID:3
SUMMARY:Gym class
DTSTART;TZID=America/Guatemala:20261130T063000
DTEND;TZID=America/Guatemala:20261130T073000
RRULE:FREQ=WEEKLY;BYDAY=MO,WE
END:VEVENT
BEGIN:VEVENT
UID:4
SUMMARY:Cancelled meeting
STATUS:CANCELLED
DTSTART:20261210T150000Z
END:VEVENT
BEGIN:VEVENT
UID:5
SUMMARY:Trip
DTSTART;VALUE=DATE:20261207
DTEND;VALUE=DATE:20261211
END:VEVENT
BEGIN:VEVENT
UID:6
SUMMARY:Next month
DTSTART:20270115T150000Z
END:VEVENT
END:VCALENDAR
"""


def test_urls_desde():
    assert urls_desde("webcal://a/x, https://b/y ,") == ["https://a/x", "https://b/y"]


def test_rango_proximos():
    assert rango_proximos(HOY) == (date(2026, 12, 10), date(2026, 12, 13))  # jueves a domingo
    assert rango_proximos(date(2026, 12, 13)) == (date(2026, 12, 14), date(2026, 12, 20))  # domingo


def test_eventos_de_hoy_y_proximos():
    eventos = eventos_entre(ICS, HOY, date(2026, 12, 13), ZONA, "respaldo")
    g = agrupar(eventos, HOY)
    assert [(e["titulo"], e["inicio"]) for e in g["hoy"]] == [
        ("Trip", None),  # todo el día primero; empezó el lunes
        ("Gym class", "06:30"),  # repetición del miércoles
        ("Dentist", "09:00"),  # 15:00 UTC → 09:00 Guatemala
    ]
    dentista = g["hoy"][2]
    assert (
        dentista["fin"] == "10:00"
        and dentista["lugar"] == "Zona 10"
        and dentista["calendario"] == "Home"
    )
    assert g["hoy"][0]["empezo_antes"] is True
    assert [(e["titulo"], e["dia_semana"]) for e in g["proximos"]] == [("Mom's birthday", "Friday")]


def test_nombre_de_respaldo_si_el_calendario_no_tiene_nombre():
    ics = ICS.replace(b"X-WR-CALNAME:Home\n", b"")
    assert eventos_entre(ics, HOY, HOY, ZONA, "calendario 1")[0]["calendario"] == "calendario 1"
