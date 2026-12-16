from datetime import date

import pytest

from snooze import programa
from snooze.guion import respaldo_parte_a
from snooze.memoria import Memoria

HOY = date(2026, 12, 9)


@pytest.fixture(autouse=True)
def sin_itunes(monkeypatch):
    """datos_cancion consulta iTunes: las pruebas no salen a la red."""
    monkeypatch.setattr(programa.cancion, "apple_id", lambda t, a: None)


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
    assert respaldo_parte_b({"sueno": {}}, c)["cierre"] == "Here's Binikini, by Rawayana."
    con = respaldo_parte_b(
        {"sueno": {"disponible": True, "horas": 7.25, "meta_horas": 8, "puntaje": 80}}, None
    )["guion"]
    assert "7.2 hours" in con or "7.3 hours" in con
    assert "score is 80" in con


CANCION_B = {"id": "vidB", "titulo": "Lovely Day", "artista": "Bill Withers"}
AYER = {
    "fecha": "2026-12-07",
    "voz": "Aoede",
    "parte_a": "https://x/parte_a.mp3",
    "cancion": {"titulo": "Superstition", "artista": "Stevie Wonder", "url": "https://y/a"},
    "salida": "https://x/salida.mp3",
}


def test_manifiesto_b_con_a_de_hoy_se_respeta():
    hoy = {**AYER, "fecha": "2026-12-08"}
    m = programa.manifiesto_para_b(hoy, date(2026, 12, 8), CANCION_B)
    assert m == hoy  # canción y voz de la A, aunque la B traiga otra


def test_manifiesto_b_sin_a_de_hoy_no_repite_la_cancion_de_ayer():
    m = programa.manifiesto_para_b(AYER, date(2026, 12, 8), CANCION_B)
    assert m["fecha"] == "2026-12-07"  # el atajo no reproduce la A vieja
    assert m["cancion"]["titulo"] == "Lovely Day"
    assert m["cancion"]["url"].endswith("vidB")
    assert m["voz"] is None  # la B usa la voz del día
    assert AYER["cancion"]["titulo"] == "Superstition"  # no muta el original


def test_manifiesto_b_sin_manifiesto():
    m = programa.manifiesto_para_b(None, date(2026, 12, 8), CANCION_B)
    assert m["fecha"] is None and m["cancion"]["titulo"] == "Lovely Day"


def test_separar_cierre_usa_el_de_claude():
    guion = "You slept well. Go for it today. Here is Mr. Blue Sky, by ELO. Enjoy."
    principal, cierre = programa.separar_cierre(guion, "Here is Mr. Blue Sky, by ELO. Enjoy.")
    assert principal == "You slept well. Go for it today."
    assert cierre == "Here is Mr. Blue Sky, by ELO. Enjoy."


def test_separar_cierre_sin_coincidencia_usa_la_regla():
    guion = "You slept well. Today is great. Here is Mr. Blue Sky, by ELO."
    assert programa.separar_cierre(guion, "otra cosa") == programa.dividir_salida(guion)
    assert programa.separar_cierre(guion, None) == programa.dividir_salida(guion)
    assert programa.separar_cierre("Solo esto.", "Solo esto.") == programa.dividir_salida(
        "Solo esto."
    )


def test_efemeride_elegida_por_anio_con_enlace():
    datos = {
        "on_this_day": [
            {"anio": 1968, "texto": "Engelbart demo", "tema": "Demo", "enlace": "https://w/demo"},
            {"anio": 1980, "texto": "Otro", "tema": "Otro", "enlace": None},
        ]
    }
    e = programa.efemeride_elegida(datos, {"efemeride_anio": 1968})
    assert e == {
        "anio": 1968,
        "texto": "Engelbart demo",
        "tema": "Demo",
        "enlace": "https://w/demo",
    }
    assert programa.efemeride_elegida(datos, {"efemeride_anio": 0}) is None
    assert programa.efemeride_elegida({}, {"efemeride_anio": 1968}) is None


def test_datos_cancion_lleva_la_duracion():
    c = programa.datos_cancion({"id": "v1", "titulo": "T", "artista": "A", "duracion_s": 226})
    assert c["duracion_s"] == 226 and c["url"].endswith("v1")


def test_version_de_la_ficha():
    v = programa.version()
    assert set(v) == {"commit", "modelo", "prompt"} and len(v["prompt"]) == 8


def test_unir_mp3_sin_ffmpeg(tmp_path, monkeypatch):
    from snooze import programa

    monkeypatch.setattr(programa.shutil, "which", lambda n: None)
    a, b, ab = tmp_path / "a.mp3", tmp_path / "b.mp3", tmp_path / "ab.mp3"
    a.write_bytes(b"AAA")
    b.write_bytes(b"BB")
    programa.unir_mp3(a, b, destino=ab)
    assert ab.read_bytes() == b"AAABB"


def test_sintetizar_por_secciones_marca_donde_empieza_cada_tema(tmp_path, monkeypatch):
    voces = {}

    def sintetizar(texto, dia, destino, voz=None):
        destino.write_bytes(texto.encode())
        voces[texto] = voz
        return voz

    # Cada línea dura lo que mide su texto (determinista aunque se graben en paralelo).
    monkeypatch.setattr(programa, "sintetizar_con_respaldo", sintetizar)
    monkeypatch.setattr(programa, "duracion_mp3", lambda ruta: len(ruta.read_bytes()) / 2)
    monkeypatch.setattr(programa.shutil, "which", lambda nombre: None)
    secciones = [
        {"tema": "saludo", "lineas": [{"quien": "host", "texto": "Hi. "}]},
        {
            "tema": "clima",
            "lineas": [
                {"quien": "cohost", "texto": "Sunny. "},
                {"quien": "host", "texto": "Hot! "},
            ],
        },
        {"tema": "cierre", "texto": "Bye."},  # sección vieja: un solo texto del host
    ]
    destino = tmp_path / "a.mp3"
    voz, linea = programa.sintetizar_por_secciones(
        secciones, date(2026, 12, 10), tmp_path, destino, "Aoede", "Charon"
    )
    assert voz == "Aoede"
    assert voces == {"Hi. ": "Aoede", "Sunny. ": "Charon", "Hot! ": "Aoede", "Bye.": "Aoede"}
    assert linea == [
        {"tema": "saludo", "inicio": 0.0},
        {"tema": "clima", "inicio": 2.0},
        {"tema": "cierre", "inicio": 8.0},
    ]
    assert destino.read_bytes() == b"Hi. Sunny. Hot! Bye."


def test_respaldo_parte_a_tambien_va_por_secciones():
    a = respaldo_parte_a(
        {
            "fecha": "2026-12-09",
            "clima": {"temp_min": 15, "temp_max": 25, "horas_con_lluvia_probable": []},
        }
    )
    assert [s["tema"] for s in a["secciones"]] == ["saludo", "clima", "cierre"]
    assert a["guion"] == " ".join(s["texto"] for s in a["secciones"])


def test_la_cancion_entra_a_mitad_del_sueno(tmp_path, monkeypatch):
    """Desde `inicio_musica`, las líneas (y el cierre) van en la salida, encima de la música."""
    subidos = {}

    def sintetizar(texto, dia, destino, voz=None):
        destino.write_bytes(texto.encode())
        return voz

    monkeypatch.setattr(programa, "sintetizar_con_respaldo", sintetizar)
    monkeypatch.setattr(programa, "duracion_mp3", lambda ruta: len(ruta.read_bytes()))
    monkeypatch.setattr(programa.shutil, "which", lambda nombre: None)
    monkeypatch.setattr(
        programa,
        "_subir",
        lambda ruta, nombre, dia: subidos.setdefault(nombre, ruta.read_bytes()) and nombre,
    )
    monkeypatch.setattr(
        programa.almacen, "leer_json_publico", lambda n: {"fecha": "2026-12-11", "voz": "Aoede"}
    )
    monkeypatch.setattr(programa.almacen, "subir_json_publico", lambda n, d: None)
    lineas = [
        {"quien": "host", "texto": "A1 "},
        {"quien": "cohost", "texto": "B2 "},
        {"quien": "host", "texto": "A3 "},
    ]
    m = programa.publicar_parte_b(
        date(2026, 12, 11),
        "x",
        None,
        "Song!",
        lineas=lineas,
        cierre_quien="cohost",
        locutores={"host": "Aoede", "cohost": "Charon"},
        inicio_musica=2,
    )
    assert subidos["parte_b.mp3"] == b"A1 B2 " and subidos["salida.mp3"] == b"A3 Song!"
    assert m["linea_salida"] == [{"tema": "sueno", "inicio": 0.0}, {"tema": "cancion", "inicio": 3}]


def test_datos_cancion_agrega_apple_id(monkeypatch):
    monkeypatch.setattr(programa.cancion, "apple_id", lambda t, a: "42")
    c = programa.datos_cancion({"id": "v1", "titulo": "T", "artista": "A"})
    assert c["apple_id"] == "42"


def test_datos_cancion_respeta_el_apple_id_que_trae(monkeypatch):
    def no_llamar(t, a):
        raise AssertionError("no debía buscar")

    monkeypatch.setattr(programa.cancion, "apple_id", no_llamar)
    c = programa.datos_cancion({"id": "v1", "titulo": "T", "artista": "A", "apple_id": "7"})
    assert c["apple_id"] == "7"
