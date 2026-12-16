"""Notificaciones push: suscripciones, envío y cuándo termina la canción."""

import json

from snooze import notificaciones
from tests.test_ajustes import AlmacenFalso

SUB = {"endpoint": "https://web.push.apple.com/abc", "keys": {"p256dh": "k", "auth": "a"}}


def test_suscribir_no_duplica():
    alm = AlmacenFalso()
    assert notificaciones.suscribir(SUB, alm) == 1
    assert notificaciones.suscribir(SUB, alm) == 1  # el mismo dispositivo otra vez
    assert notificaciones.suscribir({**SUB, "endpoint": "https://otro"}, alm) == 2


def test_enviar_y_borrar_las_vencidas(monkeypatch):
    monkeypatch.setenv("VAPID_PRIVATE_KEY", "privada")
    monkeypatch.setenv("SERVICIO_URL", "https://servicio.example")
    alm = AlmacenFalso()
    notificaciones.suscribir(SUB, alm)
    notificaciones.suscribir({**SUB, "endpoint": "https://vencida"}, alm)
    enviados = []

    class Vencida(Exception):
        response = type("R", (), {"status_code": 410})()

    def push(subscription_info, data, **_):
        if subscription_info["endpoint"] == "https://vencida":
            raise Vencida()
        enviados.append(json.loads(data))

    r = notificaciones.enviar("Hi", "Body", "/?calificar=2026-12-10", alm, push=push)
    assert r == {"enviadas": 1, "fallidas": 0, "vencidas": 1}
    assert enviados == [{"titulo": "Hi", "cuerpo": "Body", "url": "/?calificar=2026-12-10"}]
    assert [s["endpoint"] for s in notificaciones.leer(alm)[0]] == [SUB["endpoint"]]


def test_momento_de_avisar():
    # La A dura 90 s y la B estuvo lista a los 60: la B suena al terminar la A.
    assert notificaciones.momento_de_avisar(1000, 1060, 90, 40, 200, margen=0) == 1330
    # La B tardó más que la A: suena en cuanto está lista.
    assert notificaciones.momento_de_avisar(1000, 1120, 90, 40, 200, margen=0) == 1360
