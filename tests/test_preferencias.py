"""Preferencias del programa: alcances, fecha del próximo programa y pedido de canción."""

from datetime import date, datetime

import pytest

from snooze import cancion, preferencias
from snooze.memoria import Memoria
from tests.test_ajustes import AlmacenFalso

DIA = date(2026, 12, 10)


def test_limpiar():
    p = preferencias.limpiar(
        {"voz": "", "temas": [" Marvel ", "marvel", "", "tech  stuff"], "cancion": "  "}
    )
    assert p == {
        "voz": None,
        "copiloto": None,
        "actitud": None,
        "intensidad": None,
        "temas": ["Marvel", "tech stuff"],
        "cancion": None,
    }
    assert len(preferencias.limpiar({"temas": [f"t{i}" for i in range(20)]})["temas"]) == 8
    with pytest.raises(ValueError):
        preferencias.limpiar({"voz": "Nadie"})


def test_proximo_programa():
    madrugada = datetime(2026, 12, 10, 1, 30)
    assert preferencias.proximo_programa(madrugada, "2026-12-09") == DIA  # la A aún no sale
    tarde = datetime(2026, 12, 10, 20, 0)
    assert preferencias.proximo_programa(tarde, "2026-12-10") == date(2026, 12, 11)


def test_manana_reemplaza_a_siempre_solo_ese_dia():
    guardadas = {
        "siempre": {"voz": "Aoede", "temas": ["tech"], "cancion": None},
        "manana": {
            "voz": None,
            "temas": ["Marvel"],
            "cancion": "Tame Impala",
            "fecha": "2026-12-10",
        },
    }
    assert preferencias.del_dia(guardadas, DIA) == {
        "voz": "Aoede",  # mañana no eligió voz: vale la de siempre
        "copiloto": None,
        "actitud": None,
        "intensidad": None,
        "temas": ["Marvel"],
        "cancion": "Tame Impala",
    }
    otro = preferencias.del_dia(guardadas, date(2026, 12, 11))
    assert otro == {
        "voz": "Aoede",
        "copiloto": None,
        "actitud": None,
        "intensidad": None,
        "temas": ["tech"],
        "cancion": None,
    }
    assert preferencias.del_dia(None, DIA) == preferencias.VACIAS


def test_guardar_y_borrar():
    alm = AlmacenFalso({"metas": {"pasos_diaria": 12000}})
    preferencias.guardar("manana", {"cancion": "something chill"}, DIA, alm)
    preferencias.guardar("siempre", {"temas": ["philosophy"]}, DIA, alm)
    assert alm.datos["metas"] == {"pasos_diaria": 12000}  # las metas no se tocan
    assert alm.datos["preferencias"]["manana"]["fecha"] == "2026-12-10"
    assert preferencias.leer_del_dia(DIA, alm)["cancion"] == "something chill"
    preferencias.guardar("manana", {}, DIA, alm)  # vacías: se borran
    assert set(alm.datos["preferencias"]) == {"siempre"}


def test_para_la_app_oculta_las_de_mañana_ya_usadas():
    guardadas = {"manana": {"cancion": "x", "fecha": "2026-12-10"}}
    assert preferencias.para_la_app(guardadas, DIA)["manana"]["cancion"] == "x"
    vista = preferencias.para_la_app(guardadas, date(2026, 12, 11))
    assert vista["manana"] == preferencias.VACIAS and vista["proximo"] == "2026-12-11"
    assert "Aoede" in vista["voces"]


def test_si_no_se_pueden_leer_sale_sin_preferencias():
    assert preferencias.leer_del_dia(DIA, AlmacenFalso(falla=True)) == preferencias.VACIAS


CANCIONES = [
    {"id": "a", "titulo": "The Less I Know The Better", "artista": "Tame Impala"},
    {"id": "b", "titulo": "Go", "artista": "The Chemical Brothers"},
    {"id": "c", "titulo": "Mr. Blue Sky", "artista": "Electric Light Orchestra"},
]


def test_coincide():
    assert cancion.coincide(CANCIONES[0], "something by Tame Impala")
    assert cancion.coincide(CANCIONES[0], "tame")
    assert cancion.coincide(CANCIONES[2], "mr. blue sky please")
    assert not cancion.coincide(CANCIONES[1], "good vibes")  # "Go" no es "good"
    assert not cancion.coincide(CANCIONES[1], "something chill")


def test_con_pedido_de_la_playlist_va_primero():
    cands = [CANCIONES[1], CANCIONES[2]]
    r = cancion.con_pedido(cands, CANCIONES, "Tame Impala", Memoria())
    assert [c["id"] for c in r] == ["a", "b", "c"] and r[0]["pedida"]
    assert cancion.con_pedido(cands, CANCIONES, None, Memoria()) == cands


def test_con_pedido_busca_fuera_de_la_playlist():
    buscadas = [
        {"id": "z", "titulo": "Borderline", "artista": "Tame Impala"},
        {"id": "z2", "titulo": "Borderline", "artista": "Tame Impala"},  # otro álbum
    ]
    r = cancion.con_pedido(
        [CANCIONES[1]], CANCIONES[1:], "Tame Impala", Memoria(), lambda t: buscadas
    )
    assert [c["id"] for c in r] == ["z", "b"] and r[0]["fuera_de_playlist"]

    def falla(t):
        raise ConnectionError

    sin_busqueda = cancion.con_pedido([CANCIONES[1]], CANCIONES[1:], "x y z", Memoria(), falla)
    assert sin_busqueda == [CANCIONES[1]]


def test_copiloto_y_voces_apagadas():
    assert preferencias.limpiar({"copiloto": "off"})["copiloto"] == "off"
    with pytest.raises(ValueError):
        preferencias.limpiar({"voz": "off", "copiloto": "off"})
    with pytest.raises(ValueError):
        preferencias.limpiar({"copiloto": "Aoede"})  # no es voz de co-locutor


def test_locutores_del_dia():
    duo = preferencias.locutores({"voz": "Aoede", "copiloto": "Puck"}, DIA)
    assert duo == {"host": "Aoede", "cohost": "Puck"}
    assert preferencias.locutores({"voz": "Aoede", "copiloto": "off"}, DIA) == {"host": "Aoede"}
    assert preferencias.locutores({"voz": "off", "copiloto": "Puck"}, DIA) == {"host": "Puck"}
    rotacion = preferencias.locutores({}, DIA)
    assert set(rotacion) == {"host", "cohost"}  # por defecto, a dos voces
    # "manana" apaga una y "siempre" la otra: gana mañana, la otra se enciende
    assert set(preferencias.locutores({"voz": "off", "copiloto": "off"}, DIA)) == {"host"}


def test_actitud_e_intensidad():
    from snooze import estilo

    p = preferencias.limpiar({"actitud": "motivate", "intensidad": 5})
    assert (p["actitud"], p["intensidad"]) == ("motivate", 5)
    with pytest.raises(ValueError):
        preferencias.limpiar({"actitud": "angry"})
    with pytest.raises(ValueError):
        preferencias.limpiar({"intensidad": 9})
    assert preferencias.limpiar({"intensidad": 6})["intensidad"] == 6  # After Dark
    assert estilo.del_dia(p) == {
        "actitud": "motivate",
        "actitud_nombre": "Motivate me",
        "intensidad": 5,
        "intensidad_nombre": "No filter",
    }
    por_defecto = estilo.del_dia({})
    assert (por_defecto["actitud"], por_defecto["intensidad"]) == ("roast", 3)
    assert all(len(v) == 3 for v in estilo.CHISTES.values()) and set(estilo.CHISTES) == set(
        estilo.NIVELES
    )
