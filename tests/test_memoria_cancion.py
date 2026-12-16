from datetime import date, timedelta

from snooze import cancion
from snooze.memoria import Memoria

HOY = date(2026, 12, 10)


def canciones(n, artistas=None):
    return [
        {
            "id": f"v{i:03d}",
            "titulo": f"Song {i}",
            "artista": (artistas or (lambda i: f"Artist {i}"))(i),
            "album": None,
            "duracion_s": 200,
        }
        for i in range(n)
    ]


# ---------- memoria ----------


def test_recientes_excluye_hoy_y_lo_viejo():
    m = Memoria()
    m.registrar("canciones", HOY - timedelta(days=40), {"id": "a"})
    m.registrar("canciones", HOY - timedelta(days=5), {"id": "b"})
    m.registrar("canciones", HOY, {"id": "c"})
    assert [e["id"] for e in m.recientes("canciones", 30, HOY)] == ["b"]


def test_registrar_dos_veces_el_mismo_dia_no_duplica():
    m = Memoria()
    m.registrar("chistes", HOY, {"texto": "pun"})
    m.registrar("chistes", HOY, {"texto": "pun"})
    m.registrar("chistes", HOY, {"texto": "otro"})
    assert len(m.datos["chistes"]) == 2


def test_podar_y_ultima_vez():
    m = Memoria(
        {"canciones": [{"fecha": "2025-01-01", "id": "x"}, {"fecha": "2026-12-01", "id": "x"}]}
    )
    assert m.ultima_vez("canciones", "x") == "2026-12-01"
    m.podar(HOY)
    assert m.datos["canciones"] == [{"fecha": "2026-12-01", "id": "x"}]
    assert m.datos["palabras"] == []  # categorías que faltaban se crean vacías


# ---------- canción ----------


def test_normalizar_descarta_no_disponibles():
    tracks = [
        {
            "videoId": "a",
            "title": "A",
            "artists": [{"name": "X"}, {"name": "Y"}],
            "album": {"name": "Al"},
            "duration_seconds": 180,
            "isAvailable": True,
            "thumbnails": [
                {"url": "https://img/x=w60-h60-l90"},
                {"url": "https://img/x=w120-h120-l90"},
            ],
        },
        {"videoId": "b", "title": "B", "isAvailable": False},
        {"videoId": None, "title": "C"},
    ]
    assert cancion.normalizar(tracks) == [
        {
            "id": "a",
            "titulo": "A",
            "artista": "X, Y",
            "album": "Al",
            "duracion_s": 180,
            "portada": "https://img/x=w544-h544-l90",
        }
    ]
    assert cancion.normalizar([{"videoId": "z", "title": "Z"}])[0]["portada"] is None


def test_candidatas_deterministas_y_sin_recientes():
    lista = canciones(20)
    m = Memoria()
    m.registrar("canciones", HOY - timedelta(days=2), {"id": "v001", "artista": "Artist 1"})
    c1 = cancion.candidatas(lista, m, HOY)
    assert c1 == cancion.candidatas(lista, m, HOY)  # misma fecha, mismas candidatas
    assert len(c1) == cancion.CANDIDATAS and "v001" not in {c["id"] for c in c1}
    assert c1 != cancion.candidatas(lista, m, HOY + timedelta(days=1))


def test_no_repite_artista_de_los_ultimos_dias():
    lista = canciones(10, artistas=lambda i: "Mismo" if i < 5 else f"A{i}")
    m = Memoria()
    m.registrar("canciones", HOY - timedelta(days=1), {"id": "v000", "artista": "Mismo"})
    assert all(c["artista"] != "Mismo" for c in cancion.candidatas(lista, m, HOY))


def test_la_ventana_libera_las_que_sonaron_hace_tiempo():
    lista = canciones(4)
    m = Memoria()
    for i, c in enumerate(lista):  # v000 sonó hace más tiempo
        m.registrar(
            "canciones", HOY - timedelta(days=4 - i), {"id": c["id"], "artista": c["artista"]}
        )
    # ventana = 2 días: v000 (hace 4) y v001 (hace 3) ya están libres,
    # pero el artista de v001 sonó hace 3 días: solo queda v000
    assert {c["id"] for c in cancion.candidatas(lista, m, HOY)} == {"v000"}


def test_ventana():
    assert cancion.ventana_dias(95) == 47
    assert cancion.ventana_dias(500) == 60
    assert cancion.ventana_dias(1) == 1


# ---------- calificaciones 👎 / 👍 / ⭐ ----------


def test_votos_el_ultimo_manda_y_no_se_podan():
    m = Memoria()
    m.registrar("calificaciones", date(2024, 1, 1), {"id": "a", "voto": "down"})
    m.registrar("calificaciones", HOY - timedelta(days=1), {"id": "a", "voto": "up"})
    m.registrar("calificaciones", HOY - timedelta(days=1), {"id": "b", "voto": "down"})
    m.podar(HOY)
    assert m.votos() == {"a": "up", "b": "down"}
    assert len(m.datos["calificaciones"]) == 3
    m.registrar("calificaciones", HOY, {"id": "a", "voto": "ninguno"})  # quitó el voto
    assert m.votos() == {"b": "down"}


def test_down_no_vuelve_y_favorita_vuelve_antes():
    lista = canciones(40)  # ventana = 20 días; favoritas vuelven a los 10
    m = Memoria()
    m.registrar("calificaciones", HOY, {"id": "v000", "voto": "down"})
    m.registrar("calificaciones", HOY, {"id": "v001", "voto": "favorita"})
    m.registrar("canciones", HOY - timedelta(days=12), {"id": "v001", "artista": "Artist 1"})
    m.registrar("canciones", HOY - timedelta(days=12), {"id": "v002", "artista": "Artist 2"})
    ids = {c["id"] for c in cancion.candidatas(lista, m, HOY, n=40)}
    assert "v000" not in ids  # 👎
    assert "v001" in ids  # ⭐, sonó hace 12 días > 10
    assert "v002" not in ids  # normal, sonó hace 12 días < 20
    fav = next(c for c in cancion.candidatas(lista, m, HOY, n=40) if c["id"] == "v001")
    assert fav["favorita"] is True


def test_favorita_que_sono_hace_poco_sigue_bloqueada():
    lista = canciones(40)
    m = Memoria()
    m.registrar("calificaciones", HOY, {"id": "v001", "voto": "favorita"})
    m.registrar("canciones", HOY - timedelta(days=15), {"id": "v001", "artista": "Artist 1"})
    m.registrar("canciones", HOY - timedelta(days=4), {"id": "v001", "artista": "Artist 1"})
    assert "v001" not in {c["id"] for c in cancion.candidatas(lista, m, HOY, n=40)}


def test_manda_el_voto_mas_reciente_aunque_sea_de_un_programa_viejo():
    m = Memoria()
    # el 8 de dic votó 👍 la canción de ese día...
    m.registrar(
        "calificaciones",
        HOY,
        {"id": "a", "voto": "up", "votado": f"{HOY.isoformat()}T07:00:00-06:00"},
    )
    # ...y días después, desde el historial, cambió de opinión sobre un programa anterior
    m.registrar(
        "calificaciones",
        HOY - timedelta(days=30),
        {
            "id": "a",
            "voto": "down",
            "votado": f"{(HOY + timedelta(days=3)).isoformat()}T21:00:00-06:00",
        },
    )
    assert m.votos() == {"a": "down"}


def test_me_gusta_no_es_favorita():
    lista = canciones(40)
    m = Memoria()
    m.registrar("calificaciones", HOY, {"id": "v003", "voto": "up"})
    c = next(c for c in cancion.candidatas(lista, m, HOY, n=40) if c["id"] == "v003")
    assert c["favorita"] is False and c["me_gusta"] is True


def test_me_gusta_vuelve_a_los_dos_tercios():
    lista = canciones(40)  # ventana = 20 días; 👍 vuelven a los 13
    m = Memoria()
    m.registrar("calificaciones", HOY, {"id": "v001", "voto": "up"})
    m.registrar("canciones", HOY - timedelta(days=15), {"id": "v001", "artista": "Artist 1"})
    assert "v001" in {c["id"] for c in cancion.candidatas(lista, m, HOY, n=40)}


def test_los_votos_pesan_en_el_sorteo():
    lista = canciones(40)
    m = Memoria()
    for i in range(20):
        m.registrar("calificaciones", HOY, {"id": f"v{i:03d}", "voto": "favorita"})
    primeras = 0
    for d in range(60):  # en promedio, las favoritas (mitad de la lista) ganan 2 a 1
        dia = HOY + timedelta(days=d)
        c = cancion.candidatas(lista, Memoria(m.datos), dia, n=1)[0]
        primeras += c["favorita"]
    assert primeras > 30


# ---------- ID de Apple Music ----------


class Resp:
    def __init__(self, datos):
        self._datos = datos

    def raise_for_status(self):
        pass

    def json(self):
        return self._datos


def test_apple_id_por_titulo_y_artista(monkeypatch):
    resultados = {
        "results": [
            {
                "trackId": 1838792700,
                "trackName": "Lady (Hear Me Tonight) [Remix]",
                "artistName": "Modjo, X",
            },
            {"trackId": 692624266, "trackName": "Lady (Hear Me Tonight)", "artistName": "Modjo"},
        ]
    }
    monkeypatch.setattr(cancion.requests, "get", lambda *a, **k: Resp(resultados))
    assert cancion.apple_id("Lady (Hear Me Tonight)", "Modjo") == "692624266"


def test_apple_id_sin_resultado_coincidente_es_none(monkeypatch):
    datos = {"results": [{"trackId": 1, "trackName": "Otra", "artistName": "Modjo"}]}
    monkeypatch.setattr(cancion.requests, "get", lambda *a, **k: Resp(datos))
    assert cancion.apple_id("Lady", "Modjo") is None


def test_apple_id_sin_red_es_none(monkeypatch):
    def falla(*a, **k):
        raise cancion.requests.ConnectionError()

    monkeypatch.setattr(cancion.requests, "get", falla)
    assert cancion.apple_id("X", "Y") is None
