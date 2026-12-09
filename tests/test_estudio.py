"""Studio: costos estimados y avisos a partir de las fichas."""

from datetime import date, datetime, timedelta, timezone

from snooze import estudio

PRECIOS = {
    "claude": {"claude-sonnet-5-5": [2.0, 10.0]},
    "tts_por_millon_caracteres": 30.0,
    "tts_caracteres_gratis_mes": 1000,
}
HOY = date(2026, 12, 10)
AHORA = datetime(2026, 12, 10, 7, 0, tzinfo=timezone(timedelta(hours=-6)))


def ficha(fecha="2026-12-10", **extra_a):
    uso = {"modelo": "claude-sonnet-5-5", "entrada": 10_000, "salida": 2_000}
    return {
        "fecha": fecha,
        "parte_a": {"guion": {"guion": "x" * 1500, "_uso": uso}, "origen": "scheduler", **extra_a},
        "parte_b": {
            "guion": {"guion": "y" * 500, "_uso": uso},
            "datos": {"sueno": {"disponible": False}},
            "origen": "alarma",
        },
    }


def test_costo_de_un_dia():
    c = estudio.costo_de_ficha(ficha(), PRECIOS)
    # Claude: 2 × (0.01 M × $2 + 0.002 M × $10) = $0.08 · voz: 2000 caracteres × $30/M = $0.06
    assert c == {"claude": 0.08, "voz": 0.06, "caracteres": 2000}


def test_costos_del_mes_descuentan_lo_gratis():
    c = estudio.costos([ficha("2026-12-09"), ficha(), ficha("2026-11-30")], HOY, PRECIOS)
    assert c["hoy"]["total"] == 0.14
    assert c["mes"]["dias"] == 2 and c["mes"]["caracteres"] == 4000
    assert c["mes"]["voz"] == round(3000 / 1e6 * 30, 2) and c["mes"]["claude"] == 0.16


def test_avisos():
    f = ficha(origen="respaldo", avisos=["sesion_garmin: HTTPError", "clima: Timeout"])
    corridas = [{"resultado": "failure", "creada": "2026-12-09T08:00:00Z"}]
    renovado = (AHORA - timedelta(days=5)).isoformat()
    textos = [a["texto"] for a in estudio.avisos(f, corridas, renovado, AHORA)]
    assert textos[0].startswith("Garmin didn't answer")  # los errores van primero
    assert any("morning backup" in t for t in textos)
    assert "clima: Timeout" in textos
    assert any("hadn't synced your sleep" in t for t in textos)
    assert any("hasn't renewed" in t for t in textos)
    assert any("1 run ended" in t for t in textos)


def test_sin_programa_despues_de_las_4():
    assert estudio.avisos(None, [], None, AHORA)[0]["nivel"] == "error"
    madrugada = AHORA.replace(hour=3)
    assert estudio.avisos(None, [], None, madrugada) == []


def test_vista_estudio():
    v = estudio.vista_estudio(HOY, AHORA, ficha(), [ficha()], None, None, PRECIOS)
    assert v["noche"]["parte_a"]["origen_texto"] == "Cloud Scheduler"
    assert v["noche"]["parte_b"]["sueno_disponible"] is False
    assert v["corridas"] is None and v["costos"]["hoy"]["caracteres"] == 2000
