"""La memoria no se pisa cuando dos Actions la escriben a la vez."""

import copy
from datetime import date

import pytest

from snooze.memoria import Memoria

HOY = date(2026, 12, 8)


class Conflicto(Exception):
    pass


class AlmacenFalso:
    """Imita el bucket privado: cada escritura sube la versión (generation)."""

    ConflictoDeVersion = Conflicto

    def __init__(self, datos=None, falla_lectura=False):
        self.datos, self.version, self.falla_lectura = datos, (1 if datos else 0), falla_lectura
        self.antes_de_escribir = None  # para simular a otra Action metiéndose en medio

    def leer_json_privado_con_version(self, ruta):
        if self.falla_lectura:
            raise ValueError("JSON roto")
        return copy.deepcopy(self.datos), self.version

    def escribir_json_privado(self, ruta, datos, si_version=None):
        if self.antes_de_escribir:
            accion, self.antes_de_escribir = self.antes_de_escribir, None
            accion()
        if si_version is not None and si_version != self.version:
            raise Conflicto()
        self.datos, self.version = copy.deepcopy(datos), self.version + 1


def test_guardar_sin_competencia():
    alm = AlmacenFalso()
    m = Memoria.cargar(alm)
    m.registrar("chistes", HOY, {"texto": "uno"})
    assert m.guardar(HOY, alm)
    assert [e["texto"] for e in alm.datos["chistes"]] == ["uno"]


def test_voto_en_medio_no_se_pierde():
    alm = AlmacenFalso({"canciones": [{"fecha": "2026-12-07", "id": "v1"}]})
    parte_b = Memoria.cargar(alm)
    parte_b.registrar("chistes", HOY, {"texto": "chiste de la B"})

    def voto():  # calificar.yml guarda mientras la B trabaja
        otra = Memoria.cargar(alm)
        otra.registrar("calificaciones", HOY, {"id": "v1", "voto": "up"})
        otra.guardar(HOY, alm)

    alm.antes_de_escribir = voto
    assert parte_b.guardar(HOY, alm)
    assert alm.datos["calificaciones"][0]["voto"] == "up"  # el voto sigue ahí
    assert alm.datos["chistes"][0]["texto"] == "chiste de la B"
    assert alm.datos["canciones"][0]["id"] == "v1"


def test_memoria_ilegible_no_se_guarda():
    alm = AlmacenFalso({"chistes": [{"fecha": "2026-12-01", "texto": "viejo"}]}, falla_lectura=True)
    m = Memoria.cargar(alm)  # no revienta: el programa sale igual
    assert m.datos["chistes"] == []
    m.registrar("chistes", HOY, {"texto": "nuevo"})
    assert not m.guardar(HOY, alm)
    assert alm.datos["chistes"][0]["texto"] == "viejo"  # la buena sigue intacta


def test_demasiados_conflictos():
    alm = AlmacenFalso()
    m = Memoria.cargar(alm)
    alm.version = 99  # siempre otra versión: nunca coincide

    def siempre_conflicto(ruta, datos, si_version=None):
        raise Conflicto()

    alm.escribir_json_privado = siempre_conflicto
    with pytest.raises(RuntimeError):
        m.guardar(HOY, alm)
