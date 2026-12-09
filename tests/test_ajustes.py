"""Metas editables desde la app: metas.yaml + ajustes.json del bucket."""

import copy

import pytest

from snooze import ajustes, config


class Conflicto(Exception):
    pass


class AlmacenFalso:
    ConflictoDeVersion = Conflicto

    def __init__(self, datos=None, falla=False):
        self.datos, self.version, self.falla, self.conflictos = datos, (1 if datos else 0), falla, 0

    def leer_json_privado_con_version(self, ruta):
        if self.falla:
            raise ConnectionError("sin red")
        return copy.deepcopy(self.datos), self.version

    def escribir_json_privado(self, ruta, datos, si_version=None):
        if self.conflictos:
            self.conflictos -= 1
            self.version += 1  # otro proceso escribió en medio
            raise Conflicto()
        assert si_version == self.version
        self.datos, self.version = copy.deepcopy(datos), self.version + 1


def test_sin_ajustes_valen_las_del_repo():
    assert ajustes.metas(AlmacenFalso()) == config.metas()


def test_ajustes_se_aplican_encima():
    m = ajustes.metas(AlmacenFalso({"metas": {"pasos_diaria": 12000, "sueno_horas": 7.5}}))
    assert m["pasos"]["diaria"] == 12000 and m["sueno"]["horas"] == 7.5
    assert m["calorias"] == config.metas()["calorias"]  # lo demás igual


def test_si_el_bucket_falla_valen_las_del_repo():
    assert ajustes.metas(AlmacenFalso(falla=True)) == config.metas()


def test_guardar_solo_lo_distinto_al_repo():
    alm = AlmacenFalso({"metas": {"ejercicio_dias": 5}})
    fabrica = ajustes.planas(config.metas())
    vigentes = ajustes.guardar_metas(
        {"pasos_diaria": 12000, "ejercicio_dias": fabrica["ejercicio_dias"]}, alm
    )
    assert alm.datos["metas"] == {"pasos_diaria": 12000}  # ejercicio volvió al de fábrica
    assert vigentes["pasos"]["diaria"] == 12000 and "actualizado" in alm.datos


def test_guardar_reintenta_si_otro_escribio():
    alm = AlmacenFalso()
    alm.conflictos = 1
    ajustes.guardar_metas({"calorias_semanal": 20000}, alm)
    assert alm.datos["metas"] == {"calorias_semanal": 20000}


def test_metas_desconocidas():
    with pytest.raises(ValueError):
        ajustes.guardar_metas({"peso": 70}, AlmacenFalso())
