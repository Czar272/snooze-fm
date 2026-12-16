"""API del centro de control: token, vistas y rangos (sin nube)."""

from datetime import date, datetime

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from snooze import api  # noqa: E402
from snooze.vistas import vista_dia  # noqa: E402

FICHA = {
    "parte_a": {
        "datos": {
            "edicion": "regular",
            "clima": {"ciudad": "Ciudad de Guatemala"},
            "palabra_del_dia": {"palabra": "debonair", "enlace": "https://mw/debonair"},
            "errores": ["clima: Timeout"],
        },
        "guion": {"guion": "Good morning", "por_que_cancion": "Funk for a Monday."},
        "cancion": {
            "id": "v1",
            "titulo": "Superstition",
            "artista": "Stevie Wonder",
            "duracion_s": 245,
        },
        "voz": "Aoede",
        "efemeride": {"anio": 1968, "texto": "Demo", "enlace": "https://w/demo"},
    },
    "parte_b": {
        "datos": {"sueno": {"disponible": True, "horas": 7.1}, "errores": []},
        "guion": {
            "guion": "You slept well.",
            "conclusion_sueno": "Solid night.",
            "consejo": "Bed by 23:00.",
        },
    },
}


def url(nombre):
    return f"https://x/2026-12-09/{nombre}"


def test_vista_dia_completa():
    v = vista_dia("2026-12-09", FICHA, None, {"v1": "favorita"}, url)
    assert v["cancion"]["voto"] == "favorita" and v["cancion"]["por_que"] == "Funk for a Monday."
    assert v["cancion"]["url"].endswith("v1") and v["cancion"]["duracion_s"] == 245
    assert v["audios"] == {
        "parte_a": url("parte_a.mp3"),
        "parte_b": url("parte_b.mp3"),
        "salida": url("salida.mp3"),
    }
    assert v["conclusion_sueno"] == "Solid night." and v["consejo"] == "Bed by 23:00."
    assert v["palabra"]["enlace"] == "https://mw/debonair"
    assert v["efemeride"]["enlace"] == "https://w/demo"
    assert v["errores"] == ["clima: Timeout"]
    assert "dato_curioso" not in v  # vacíos fuera


def test_vista_sin_programa():
    assert vista_dia("2026-12-09", None, None, {}, url) is None


def test_vista_solo_b_con_cancion_del_manifiesto():
    m = {
        "parte_b_fecha": "2026-12-09",
        "cancion": {"titulo": "T", "artista": "A", "url": "https://music.youtube.com/watch?v=v9"},
    }
    v = vista_dia("2026-12-09", {"parte_b": FICHA["parte_b"]}, m, {}, url)
    assert v["cancion"]["id"] == "v9" and "parte_a" not in v["audios"]


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "secreto")
    fichas = {"fichas/2026-12-08.json": FICHA}
    monkeypatch.setattr(api.almacen, "leer_json_privado", lambda r: fichas.get(r))
    monkeypatch.setattr(api.almacen, "leer_json_publico", lambda n: None)
    monkeypatch.setattr(api.almacen, "url_publica", lambda n: f"https://x/{n}")
    monkeypatch.setattr(api.Memoria, "cargar", classmethod(lambda cls: cls()))
    monkeypatch.setattr(api.programa, "hoy_local", lambda: date(2026, 12, 9))
    monkeypatch.setattr(api.ajustes, "metas", lambda: api.ajustes.config.metas())
    monkeypatch.setattr(
        api.almacen, "leer_jsons_privados", lambda c, d, h: [{"fecha": d}, {"fecha": h}]
    )
    return TestClient(api.app)


AUTH = {"Authorization": "Bearer secreto"}


def test_sin_token_o_con_token_malo(cliente):
    assert cliente.get("/api/salud").json() == {"ok": True}
    assert cliente.get("/api/hoy").status_code == 401
    assert cliente.get("/api/hoy", headers={"Authorization": "Bearer otro"}).status_code == 401


def test_sin_api_token_configurado_nadie_entra(cliente, monkeypatch):
    monkeypatch.delenv("API_TOKEN")
    assert cliente.get("/api/hoy", headers={"Authorization": "Bearer "}).status_code == 401


def test_hoy_cae_a_ayer_antes_de_las_2(cliente):
    r = cliente.get("/api/hoy", headers=AUTH)
    assert r.status_code == 200 and r.json()["fecha"] == "2026-12-08"
    assert r.json()["audios"]["parte_a"] == "https://x/2026-12-08/parte_a.mp3"


def test_dia_y_errores(cliente):
    assert cliente.get("/api/dia/2026-12-08", headers=AUTH).json()["voz"] == "Aoede"
    assert cliente.get("/api/dia/2026-12-01", headers=AUTH).status_code == 404
    assert cliente.get("/api/dia/ayer", headers=AUTH).status_code == 400


def test_rango_de_dias(cliente):
    r = cliente.get("/api/dias?desde=2026-12-01&hasta=2026-12-08", headers=AUTH)
    assert r.json() == [{"fecha": "2026-12-01"}, {"fecha": "2026-12-08"}]
    assert (
        cliente.get("/api/dias?desde=2026-12-08&hasta=2026-12-01", headers=AUTH).status_code == 400
    )
    assert (
        cliente.get("/api/dias?desde=2026-01-01&hasta=2026-12-08", headers=AUTH).status_code == 400
    )


def test_calificar(cliente, monkeypatch):
    llamadas = []

    def falso(voto, dia):
        llamadas.append((voto, dia))
        if dia == date(2026, 12, 1):
            raise LookupError("No hay canción registrada para el 2026-12-01.")
        return {"id": "v1", "titulo": "Superstition", "artista": "Stevie Wonder"}

    monkeypatch.setattr(api.flujos, "calificar", falso)
    r = cliente.post(
        "/api/calificar", json={"voto": "favorita", "fecha": "2026-12-08"}, headers=AUTH
    )
    assert r.json() == {"voto": "favorita", "id": "v1", "titulo": "Superstition"}
    assert llamadas == [("favorita", date(2026, 12, 8))]
    assert (
        cliente.post(
            "/api/calificar", json={"voto": "meh", "fecha": "2026-12-08"}, headers=AUTH
        ).status_code
        == 422
    )
    assert (
        cliente.post(
            "/api/calificar", json={"voto": "up", "fecha": "2026-12-01"}, headers=AUTH
        ).status_code
        == 404
    )
    assert (
        cliente.post("/api/calificar", json={"voto": "up", "fecha": "2026-12-08"}).status_code
        == 401
    )


def test_semana(cliente, monkeypatch):
    pedidos = []

    def leer(c, d, h):
        pedidos.append((c, d, h))
        return []

    monkeypatch.setattr(api.almacen, "leer_jsons_privados", leer)
    v = cliente.get("/api/semana", headers=AUTH).json()  # hoy = miércoles 9
    assert (v["desde"], v["hasta"]) == ("2026-12-07", "2026-12-13")
    assert pedidos[-1] == ("dias", "2026-12-07", "2026-12-13")
    v = cliente.get("/api/semana?fecha=2026-12-03", headers=AUTH).json()
    assert v["desde"] == "2026-11-30" and not v["en_curso"]
    assert cliente.get("/api/semana?fecha=x", headers=AUTH).status_code == 400


def test_index_sin_cache(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<title>Snooze FM</title>")
    (tmp_path / "assets" / "app-123.js").write_text("1")
    web = TestClient(api.AppWeb(directory=tmp_path, html=True))
    assert web.get("/").headers["cache-control"] == "no-cache"
    assert "immutable" in web.get("/assets/app-123.js").headers["cache-control"]


def test_metas(cliente, monkeypatch):
    guardadas = {}

    def guardar(cambios):
        guardadas.update(cambios)
        return api.ajustes.aplicar(api.ajustes.config.metas(), {"metas": guardadas})

    monkeypatch.setattr(api.ajustes, "guardar_metas", guardar)
    v = cliente.get("/api/metas", headers=AUTH).json()
    assert v["metas"]["pasos_diaria"] == 10000 and v["de_fabrica"]["sueno_horas"] == "garmin"
    r = cliente.put("/api/metas", json={"pasos_diaria": 12000, "sueno_horas": 7.5}, headers=AUTH)
    assert r.status_code == 200 and r.json()["metas"]["pasos_diaria"] == 12000
    assert guardadas == {"pasos_diaria": 12000, "sueno_horas": 7.5}
    assert (
        cliente.put("/api/metas", json={"intensidad_semanal": "garmin"}, headers=AUTH).status_code
        == 200
    )
    assert cliente.put("/api/metas", json={"ejercicio_dias": 9}, headers=AUTH).status_code == 422
    assert (
        cliente.put("/api/metas", json={"pasos_diaria": "mucho"}, headers=AUTH).status_code == 422
    )
    assert cliente.put("/api/metas", json={}, headers=AUTH).status_code == 400
    assert cliente.put("/api/metas", json={"pasos_diaria": 12000}).status_code == 401


def test_historial(cliente, monkeypatch):
    pedidos = []
    fechas = ["2026-09-01", "2026-09-20", "2026-12-07", "2026-12-08", "2026-12-10"]
    fichas = {"2026-12-07": {"fecha": "2026-12-07"}, "2026-12-08": {**FICHA, "fecha": "2026-12-08"}}

    def leer(c, d, h):
        pedidos.append((c, d, h))
        return [fichas.get(f, {"fecha": f}) for f in fechas if d <= f <= h]

    monkeypatch.setattr(api.almacen, "nombres_privados", lambda c: fechas)
    monkeypatch.setattr(api.almacen, "leer_jsons_privados", leer)
    v = cliente.get("/api/historial", headers=AUTH).json()  # hoy = 9: el 10 no, el 1/9 tampoco
    assert pedidos[-1] == ("fichas", "2026-09-20", "2026-12-08") and v["antes"] is None
    assert v["dias"][0] == {
        "fecha": "2026-12-08",
        "edicion": "regular",
        "cancion": {
            "id": "v1",
            "titulo": "Superstition",
            "artista": "Stevie Wonder",
            "url": "https://music.youtube.com/watch?v=v1",
        },
        "sueno_horas": 7.1,
        "palabra": "debonair",
        "efemeride": {"anio": 1968},
        "con_audio": True,
    }
    assert len(v["dias"]) == 1  # el 7 y el 20/9 no tienen programa
    # Por páginas: de a uno.
    v = cliente.get("/api/historial?n=1", headers=AUTH).json()
    assert pedidos[-1] == ("fichas", "2026-12-08", "2026-12-08") and v["antes"] == "2026-12-07"
    v = cliente.get("/api/historial?n=1&hasta=2026-12-07", headers=AUTH).json()
    assert v == {"dias": [], "antes": "2026-09-20"}
    n = len(pedidos)
    v = cliente.get("/api/historial?hasta=2026-09-10", headers=AUTH).json()
    assert v == {"dias": [], "antes": None} and len(pedidos) == n
    assert cliente.get("/api/historial?n=91", headers=AUTH).status_code == 422


def test_rehacer_y_programar(cliente, monkeypatch):
    lanzadas = []
    monkeypatch.setattr(api.acciones, "lanzar", lambda a: lanzadas.append(a))
    monkeypatch.setattr(api.acciones, "ultima_corrida", lambda a: {"estado": "queued"})
    assert cliente.post("/api/rehacer").status_code == 401
    assert cliente.post("/api/rehacer", headers=AUTH).json() == {"lanzada": "rehacer"}
    assert cliente.get("/api/rehacer", headers=AUTH).json() == {"corrida": {"estado": "queued"}}

    # Cloud Scheduler: el token personal sirve, y también un ID token de su cuenta.
    monkeypatch.setenv("SCHEDULER_SA", "cron@p.iam.gserviceaccount.com")
    monkeypatch.setattr(
        api,
        "_token_de_google",
        lambda t: "cron@p.iam.gserviceaccount.com" if t == "g.o.k" else "x@y",
    )
    assert cliente.post("/api/programar/parte-a", headers=AUTH).status_code == 200
    assert (
        cliente.post(
            "/api/programar/parte-a", headers={"Authorization": "Bearer g.o.k"}
        ).status_code
        == 200
    )
    assert (
        cliente.post(
            "/api/programar/parte-a", headers={"Authorization": "Bearer o.t.ro"}
        ).status_code
        == 401
    )
    # El ID token de Google no abre el resto de la API.
    assert (
        cliente.post("/api/rehacer", headers={"Authorization": "Bearer g.o.k"}).status_code == 401
    )
    assert lanzadas == ["rehacer", "parte-a", "parte-a"]


def test_rehacer_sin_token_de_github(cliente, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    r = cliente.post("/api/rehacer", headers=AUTH)
    assert r.status_code == 503


def test_token_de_google_sin_configurar(monkeypatch):
    monkeypatch.delenv("SERVICIO_URL", raising=False)
    assert api._token_de_google("a.b.c") is None


def test_preferencias(cliente, monkeypatch):
    from tests.test_ajustes import AlmacenFalso

    alm = AlmacenFalso()
    monkeypatch.setattr(api.ajustes, "_almacen", lambda: alm)
    monkeypatch.setattr(api.preferencias, "ahora", lambda: datetime(2026, 12, 9, 20, 0))
    monkeypatch.setattr(api.almacen, "leer_json_publico", lambda n: {"fecha": "2026-12-09"})
    v = cliente.get("/api/preferencias", headers=AUTH).json()
    assert v["proximo"] == "2026-12-10" and v["siempre"]["temas"] == []
    assert v["muestras"]["Aoede"] == "https://x/muestras/Aoede.mp3"
    assert v["chistes"]["5"][0] == "https://x/muestras/chistes/5-0.mp3"
    assert v["actitudes"]["roast"] == "Roast me" and v["niveles"]["4"] == "Dark"
    r = cliente.put(
        "/api/preferencias",
        json={"alcance": "manana", "voz": "Aoede", "cancion": "Tame Impala"},
        headers=AUTH,
    )
    assert r.status_code == 200 and r.json()["manana"]["voz"] == "Aoede"
    assert alm.datos["preferencias"]["manana"]["fecha"] == "2026-12-10"
    malo = {"alcance": "siempre", "voz": "Nadie"}
    assert cliente.put("/api/preferencias", json=malo, headers=AUTH).status_code == 400
    assert cliente.put("/api/preferencias", json={"alcance": "x"}, headers=AUTH).status_code == 422
    assert cliente.put("/api/preferencias", json={"alcance": "siempre"}).status_code == 401


def test_estudio(cliente, monkeypatch):
    monkeypatch.setattr(api.almacen, "leer_jsons_privados", lambda c, d, h: [])
    monkeypatch.setattr(api.almacen, "actualizado_privado", lambda r: None)
    monkeypatch.setattr(api.preferencias, "ahora", lambda: datetime(2026, 12, 9, 8, 0))

    def sin_token(n=12):
        raise api.acciones.SinToken("falta")

    monkeypatch.setattr(api.acciones, "corridas", sin_token)
    v = cliente.get("/api/estudio", headers=AUTH).json()
    assert v["fecha"] == "2026-12-09" and v["corridas"] is None
    assert v["podcast"] == "https://x/feed.xml"
    assert v["avisos"][0]["nivel"] == "error"  # no hay ficha de hoy
    assert cliente.get("/api/estudio").status_code == 401


def test_notificaciones(cliente, monkeypatch):
    from tests.test_ajustes import AlmacenFalso

    alm = AlmacenFalso()
    monkeypatch.setattr(api.notificaciones, "_almacen", lambda: alm)
    v = cliente.get("/api/notificaciones", headers=AUTH).json()
    assert v["suscripciones"] == 0 and len(v["publica"]) > 80
    sub = {"endpoint": "https://web.push.apple.com/x", "keys": {"p256dh": "k", "auth": "a"}}
    r = cliente.post("/api/notificaciones/suscripcion", json=sub, headers=AUTH)
    assert r.json() == {"suscripciones": 1}
    malo = {"endpoint": "http://inseguro", "keys": {}}
    assert (
        cliente.post("/api/notificaciones/suscripcion", json=malo, headers=AUTH).status_code == 422
    )
    monkeypatch.delenv("VAPID_PRIVATE_KEY", raising=False)
    assert cliente.post("/api/notificaciones/prueba", headers=AUTH).status_code == 503


def test_precarga(cliente, monkeypatch):
    publicados = {}
    archivos = {
        "manana.json": {
            "fecha": "2026-12-11",
            "cancion": {"url": "https://m/x"},
            "precargada": None,
        },
        "hoy.json": {"fecha": "2026-12-11", "cancion": {"url": "https://m/x"}},
    }
    monkeypatch.setattr(api.almacen, "leer_json_publico", lambda n: archivos.get(n))
    monkeypatch.setattr(
        api.almacen, "subir_json_publico", lambda n, d: publicados.__setitem__(n, d)
    )
    r = cliente.post("/api/precarga", headers=AUTH)
    assert r.status_code == 200 and r.json()["fecha"] == "2026-12-11"
    assert publicados["manana.json"]["precargada"] and publicados["hoy.json"]["precargada"] == "si"
    assert cliente.post("/api/precarga").status_code == 401
    archivos.pop("manana.json")
    assert cliente.post("/api/precarga", headers=AUTH).status_code == 404


def test_parte_b_lanza_con_origen_app_e_inicio(cliente, monkeypatch):
    llamadas = []
    monkeypatch.setattr(api.acciones, "lanzar", lambda a, inputs=None: llamadas.append((a, inputs)))
    r = cliente.post("/api/parte-b", json={"inicio_a": 1765900000}, headers=AUTH)
    assert r.status_code == 200 and llamadas == [("parte-b", {"inicio_a": "1765900000"})]


def test_parte_b_sin_inicio_no_manda_inputs(cliente, monkeypatch):
    llamadas = []
    monkeypatch.setattr(api.acciones, "lanzar", lambda a, inputs=None: llamadas.append((a, inputs)))
    r = cliente.post("/api/parte-b", json={"inicio_a": None}, headers=AUTH)
    assert r.status_code == 200 and llamadas == [("parte-b", None)]


def test_nativo_da_las_urls(cliente, monkeypatch):
    monkeypatch.setattr(api.almacen, "url_publica", lambda n: f"https://x/{n}")
    v = cliente.get("/api/nativo", headers=AUTH).json()
    assert v == {
        "manifiesto": "https://x/hoy.json",
        "manana": "https://x/manana.json",
        "version_api": 1,
    }
