from datetime import date

from snooze.colector_efemerides import elegir_efemerides
from snooze.colector_palabra import _recortar, resumir_palabra

HOY = date(2026, 12, 8)


def evento(anio, texto, extracto="Something nice."):
    return {
        "year": anio,
        "text": texto,
        "pages": [{"normalizedtitle": "Tema", "extract": extracto}],
    }


def test_efemerides_conserva_todas_y_limpia():
    datos = {
        "selected": [
            evento(2024, "The Syrian civil war ended."),
            evento(1991, "Leaders signed the Accords (signing pictured), dissolving the union."),
            evento(2013, "A band played in Antarctica (pictured)."),
            evento(2000, ""),
        ]
    }
    e = elegir_efemerides(datos, HOY)
    assert [x["texto"] for x in e] == [
        "The Syrian civil war ended.",
        "Leaders signed the Accords, dissolving the union.",
        "A band played in Antarctica.",
    ]
    assert e[1]["hace_anios"] == 35 and e[1]["tema"] == "Tema"


RSS = b"""<?xml version='1.0' encoding='UTF-8'?>
<rss xmlns:merriam="https://www.merriam-webster.com/word-of-the-day" version="2.0"><channel>
<item><title>debonair</title><pubDate>Mon, 07 Dec 2026 00:00:01 -0500</pubDate>
<description>&lt;p&gt;x&lt;/p&gt;</description></item>
<item><title>vis-&#224;-vis</title><link>https://www.merriam-webster.com/word-of-the-day/vis-a-vis-2026-12-08</link><pubDate>Tue, 08 Dec 2026 00:00:01 -0500</pubDate>
<merriam:shortdef>in relation to</merriam:shortdef>
<description><![CDATA[<p><strong>vis-&agrave;-vis</strong> &#149; \\VEEZ-uh-VEE\\&nbsp; &#149; <em>preposition</em><br />
<p>Meaning text.</p><p>// The candidate was asked where they stood.</p><p>// Second example.</p>
<p><a href="x">See the entry ></a></p><p><strong>Did you know?</strong><br /><p>It comes from French.</p></p>]]></description>
</item></channel></rss>"""


def test_palabra_del_dia_elige_la_de_hoy():
    p = resumir_palabra(RSS, HOY)
    assert p == {
        "palabra": "vis-à-vis",
        "pronunciacion": "VEEZ-uh-VEE",
        "categoria": "preposition",
        "definicion": "in relation to",
        "ejemplo": "The candidate was asked where they stood.",
        "origen": "It comes from French.",
        "fecha": "2026-12-08",
        "enlace": "https://www.merriam-webster.com/word-of-the-day/vis-a-vis-2026-12-08",
    }


def test_palabra_sin_la_de_hoy_usa_la_mas_reciente():
    assert resumir_palabra(RSS, date(2026, 12, 25))["palabra"] == "debonair"


def test_recortar_en_fin_de_oracion():
    texto = "One sentence here. " * 50
    r = _recortar(texto, 100)
    assert len(r) <= 100 and r.endswith(".")
