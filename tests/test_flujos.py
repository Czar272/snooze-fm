"""Flujos sin nube: lo que se decide antes de tocar Garmin, Claude o la voz."""

from datetime import date

import pytest

from snooze import flujos

HOY = date(2026, 12, 9)


def test_parte_a_ya_publicada_no_hace_nada(monkeypatch):
    monkeypatch.setattr(flujos.almacen, "leer_json_publico", lambda n: {"fecha": "2026-12-09"})
    r = flujos.parte_a(HOY)
    assert r.hecho is False and r.avisos == []


def test_parte_b_ya_publicada_no_hace_nada(monkeypatch):
    monkeypatch.setattr(
        flujos.almacen, "leer_json_publico", lambda n: {"parte_b_fecha": "2026-12-09"}
    )
    assert flujos.parte_b(HOY).hecho is False


def test_cancion_del_dia_de_la_ficha(monkeypatch):
    c = {"id": "v1", "titulo": "T", "artista": "A"}
    monkeypatch.setattr(flujos.almacen, "leer_json_privado", lambda r: {"parte_a": {"cancion": c}})
    assert flujos.cancion_del_dia(HOY) == c


def test_cancion_del_dia_elegida_por_la_b(monkeypatch):
    monkeypatch.setattr(flujos.almacen, "leer_json_privado", lambda r: None)
    monkeypatch.setattr(
        flujos.almacen,
        "leer_json_publico",
        lambda n: {
            "fecha": "2026-12-08",  # la A no salió hoy
            "parte_b_fecha": "2026-12-09",
            "cancion": {"titulo": "T", "artista": "A", "url": "https://m.youtube.com/watch?v=v9"},
        },
    )
    assert flujos.cancion_del_dia(HOY)["id"] == "v9"
    assert flujos.cancion_del_dia(date(2026, 12, 8)) is None


def test_calificar_voto_invalido():
    with pytest.raises(ValueError):
        flujos.calificar("meh", HOY)


def test_parte_a_de_respaldo(monkeypatch):
    """Sin A de hoy, la B la genera (sin dias/) y trae su audio para ir dentro de la B."""
    llamadas = []

    def parte_a(hoy, forzar=False, dias_anteriores=True, origen=None):
        llamadas.append(dias_anteriores)
        return flujos.Resultado(True, "ok", ["clima: Timeout"])

    class Audio:
        content = b"AUDIO-A"

        def raise_for_status(self):
            pass

    monkeypatch.setattr(flujos, "parte_a", parte_a)
    monkeypatch.setattr(
        flujos.almacen, "leer_json_privado", lambda r: {"parte_a": {"guion": {"guion": "Hi"}}}
    )
    monkeypatch.setattr(flujos.almacen, "leer_json_publico", lambda n: {"parte_a": "https://x/a"})
    monkeypatch.setattr(flujos.requests, "get", lambda url, timeout: Audio())
    avisos = []
    a, audio = flujos._parte_a_de_respaldo(HOY, avisos)
    assert a == {"guion": {"guion": "Hi"}} and audio == b"AUDIO-A" and llamadas == [False]
    assert avisos == ["no había parte A de hoy: se generó en la mañana", "clima: Timeout"]


def test_parte_a_de_respaldo_que_falla(monkeypatch):
    def parte_a(*a, **k):
        raise RuntimeError("sin Claude")

    monkeypatch.setattr(flujos, "parte_a", parte_a)
    avisos = []
    assert flujos._parte_a_de_respaldo(HOY, avisos) == ({}, None)
    assert avisos[-1].startswith("parte A de respaldo: RuntimeError")
