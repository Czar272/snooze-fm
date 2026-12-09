"""El modo ensayo publica en ensayo/ y no toca el programa real (salvo los tokens de Garmin)."""

from snooze import almacen


def test_rutas_normales(monkeypatch):
    monkeypatch.delenv("SNOOZE_ENSAYO", raising=False)
    monkeypatch.setenv("AUDIO_PREFIX", "secreto")
    assert almacen.ruta_privada("memoria/memoria.json") == "memoria/memoria.json"
    assert almacen.carpeta_publica() == "secreto"


def test_rutas_en_ensayo(monkeypatch):
    monkeypatch.delenv("SNOOZE_ENSAYO", raising=False)
    monkeypatch.setenv("AUDIO_PREFIX", "secreto")
    almacen.activar_ensayo()
    assert almacen.en_ensayo()
    assert almacen.ruta_privada("memoria/memoria.json") == "ensayo/memoria/memoria.json"
    assert almacen.ruta_privada("fichas/2026-12-08.json") == "ensayo/fichas/2026-12-08.json"
    assert almacen.ruta_privada("garmin/garmin_tokens.json") == "garmin/garmin_tokens.json"
    assert almacen.carpeta_publica() == "secreto/ensayo"
