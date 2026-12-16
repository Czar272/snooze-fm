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


def test_limite_espera_por_duracion_de_la_a():
    """La B espera el sueño hasta poco antes de que termine la A (contada desde el disparo)."""
    m = {"duracion_a": 150}
    assert flujos._limite_espera_sueno(m, inicio=1000) == 1000 + 150 - flujos.RESERVA_B_S


def test_limite_espera_sin_duracion_usa_la_linea_de_tiempo():
    m = {"linea_a": [{"tema": "saludo", "inicio": 0}, {"tema": "cierre", "inicio": 120}]}
    assert flujos._limite_espera_sueno(m, inicio=0) == 120 + 10 - flujos.RESERVA_B_S
    assert flujos._limite_espera_sueno({}, inicio=0) == 0  # sin datos: no espera


def _recolector(disponibles):
    """Un recolectar(hoy, memoria, g) falso: devuelve el sueño de cada intento en orden."""
    intentos = []

    def recolectar(hoy, memoria, g):
        intentos.append(1)
        return {"sueno": {"disponible": disponibles[len(intentos) - 1]}, "errores": []}

    return recolectar, intentos


def test_espera_el_sueno_hasta_que_aparece(monkeypatch):
    reloj = [0.0]
    monkeypatch.setattr(flujos.time, "time", lambda: reloj[0])
    monkeypatch.setattr(flujos.time, "sleep", lambda s: reloj.__setitem__(0, reloj[0] + s))
    recolectar, intentos = _recolector([False, False, True, True])
    datos = flujos._esperando_sueno(recolectar, limite=100)(HOY, None, object())
    assert datos["sueno"]["disponible"] is True and len(intentos) == 3
    assert datos["espera_sueno_s"] == 2 * flujos.ESPERA_SUENO_S


def test_deja_de_esperar_al_llegar_al_limite(monkeypatch):
    reloj = [0.0]
    monkeypatch.setattr(flujos.time, "time", lambda: reloj[0])
    monkeypatch.setattr(flujos.time, "sleep", lambda s: reloj.__setitem__(0, reloj[0] + s))
    recolectar, intentos = _recolector([False] * 50)
    datos = flujos._esperando_sueno(recolectar, limite=35)(HOY, None, object())
    assert datos["sueno"]["disponible"] is False
    assert reloj[0] <= 35 and len(intentos) == 1 + int(35 // flujos.ESPERA_SUENO_S)


def test_sin_sesion_de_garmin_no_espera(monkeypatch):
    monkeypatch.setattr(flujos.time, "sleep", lambda s: pytest.fail("no debía esperar"))
    recolectar, intentos = _recolector([False])
    flujos._esperando_sueno(recolectar, limite=10**12)(HOY, None, None)
    assert len(intentos) == 1


def test_parte_b_origen_app_espera_el_sueno(monkeypatch):
    monkeypatch.setenv("SNOOZE_ORIGEN", "app")
    assert flujos._origen() in flujos.ORIGENES_ALARMA


def test_limite_desde_inicio_a(monkeypatch):
    monkeypatch.setenv("INICIO_A", "5000")
    assert flujos._inicio_disparo() == 5000.0
