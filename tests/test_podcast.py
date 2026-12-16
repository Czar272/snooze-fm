"""Feed de podcast: un episodio por programa, del más nuevo al más viejo."""

import xml.dom.minidom

from snooze.podcast import generar_feed


def test_feed():
    episodios = [
        {
            "nombre": "2026-12-08/programa.mp3",
            "url": "https://x/2026-12-08/programa.mp3",
            "bytes": 10,
        },
        {
            "nombre": "2026-12-09/programa.mp3",
            "url": "https://x/2026-12-09/programa.mp3",
            "bytes": 20,
        },
    ]
    fichas = {
        "2026-12-09": {
            "parte_a": {"cancion": {"titulo": "Feeling Good", "artista": "Michael Bublé"}},
            "parte_b": {"guion": {"conclusion_sueno": "Short night & rough."}},
        }
    }
    d = xml.dom.minidom.parseString(generar_feed(episodios, fichas))
    items = d.getElementsByTagName("item")
    titulos = [i.getElementsByTagName("title")[0].firstChild.data for i in items]
    assert titulos == [
        "Wednesday, December 9 · Feeling Good — Michael Bublé",
        "Tuesday, December 8",
    ]
    assert items[0].getElementsByTagName("enclosure")[0].getAttribute("length") == "20"
    assert "Short night & rough." in items[0].getElementsByTagName("description")[0].firstChild.data


def test_portada_sale_de_servicio_url(monkeypatch):
    monkeypatch.setenv("SERVICIO_URL", "https://servicio.example/")
    assert 'href="https://servicio.example/icono-512.png"' in generar_feed([], {})


def test_feed_sin_servicio_url_va_sin_portada(monkeypatch):
    monkeypatch.delenv("SERVICIO_URL", raising=False)
    assert "itunes:image" not in generar_feed([], {})
