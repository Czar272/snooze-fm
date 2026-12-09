from datetime import date

from snooze import programa
from snooze.guion import respaldo_parte_a
from snooze.memoria import Memoria

HOY = date(2026, 12, 9)


def test_dividir_salida():
    p, s = programa.dividir_salida("One. Two! Three? Four. Five.")
    assert (p, s) == ("One. Two! Three?", "Four. Five.")
    assert programa.dividir_salida("Only one sentence.") == ("Only one sentence.", "")
    assert programa.dividir_salida("First. Second.") == ("First.", "Second.")


def test_respaldo_parte_a_sin_claude():
    datos = {
        "fecha": "2026-12-09",
        "clima": {"temp_min": 15, "temp_max": 25, "horas_con_lluvia_probable": [14, 15]},
        "palabra_del_dia": {"palabra": "vis-à-vis", "definicion": "in relation to"},
        "candidatas_cancion": [{"id": "abc"}],
    }
    a = respaldo_parte_a(datos)
    assert a["guion"].startswith("Good morning, Cesar! It's Wednesday, December 9")
    assert "umbrella" in a["guion"] and "vis-à-vis" in a["guion"]
    assert a["guion"].endswith("Now, let's see how you slept.") and a["cancion_id"] == "abc"
    assert respaldo_parte_a({"fecha": "2026-12-09"})["cancion_id"] == ""


def test_registrar_en_memoria():
    m = Memoria()
    guion = {
        "chistes": ["mouse pun", "ocean pun"],
        "dato_curioso": "",
        "efemeride": "Mother of All Demos",
    }
    programa.registrar_en_memoria(
        m, HOY, guion, {"id": "v1", "titulo": "T", "artista": "A"}, {"palabra": "vis-à-vis"}
    )
    assert [e["texto"] for e in m.datos["chistes"]] == ["mouse pun", "ocean pun"]
    assert m.datos["datos_curiosos"] == []
    assert m.datos["efemerides"][0]["texto"] == "Mother of All Demos"
    assert m.datos["canciones"] == [
        {"fecha": "2026-12-09", "id": "v1", "titulo": "T", "artista": "A"}
    ]
    assert m.datos["palabras"][0]["id"] == "vis-à-vis"


def test_respaldo_parte_b():
    from snooze.guion import respaldo_parte_b

    c = {"titulo": "Binikini", "artista": "Rawayana"}
    sin = respaldo_parte_b({"sueno": {"disponible": False}}, c)["guion"]
    assert "hasn't synced" in sin and sin.endswith("Here's Binikini, by Rawayana.")
    con = respaldo_parte_b(
        {"sueno": {"disponible": True, "horas": 7.25, "meta_horas": 8, "puntaje": 80}}, None
    )["guion"]
    assert "7.2 hours" in con or "7.3 hours" in con
    assert "score is 80" in con
