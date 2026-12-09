"""Vista de la semana para Progress (función pura)."""

from datetime import date

from snooze.vistas import vista_semana

METAS = {
    "pasos": {"diaria": 10000},
    "calorias": {"semanal": 21000},
    "ejercicio": {"dias_por_semana": 4},
    "minutos_intensidad": {"semanal": "garmin"},
    "sueno": {"horas": "garmin"},
}
LUNES = date(2026, 12, 7)


def doc(fecha, pasos, kcal, intensidad=0, actividades=(), horas=None, puntaje=None):
    return {
        "fecha": fecha,
        "actividad": {
            "sin_datos": pasos is None and kcal is None,
            "pasos": pasos,
            "kcal_totales": kcal,
            "minutos_intensidad": intensidad,
            "actividades": list(actividades),
        },
        "sueno": {
            "disponible": horas is not None,
            "horas": horas,
            "puntaje": puntaje,
            "meta_horas": 8.0,
        },
        "meta_intensidad_garmin": 150,
    }


def test_semana_en_curso():
    docs = [
        doc("2026-12-07", 12000, 3000, 30, [{"tipo": "running"}], horas=7.5, puntaje=80),
        doc("2026-12-08", 8000, 2500, 10, horas=6.5, puntaje=70),
    ]
    v = vista_semana(LUNES, date(2026, 12, 9), docs, METAS)  # miércoles
    assert [d["estado"] for d in v["dias"]] == ["pasado", "pasado", "hoy"] + ["futuro"] * 4
    assert v["en_curso"] and v["dias_restantes"] == 5
    assert v["pasos"] == {"meta_diaria": 10000, "promedio": 10000, "dias_meta": 1}
    assert v["kcal"]["total"] == 5500 and v["kcal"]["por_dia_restante"] == round(15500 / 5)
    assert v["ejercicio"]["total"] == 1 and v["intensidad"]["total"] == 40
    assert v["intensidad"]["meta"] == 150
    assert v["sueno"] == {
        "promedio_horas": 7.0,
        "promedio_puntaje": 75,
        "meta_horas": 8.0,
        "noches": 2,
    }


def test_semana_pasada_y_dias_sin_datos():
    docs = [doc("2026-12-07", None, None)]
    v = vista_semana(LUNES, date(2026, 12, 20), docs, METAS)
    assert not v["en_curso"] and v["dias_restantes"] == 0
    assert v["dias"][0]["con_datos"] is False and v["pasos"]["promedio"] is None
    assert v["kcal"]["por_dia_restante"] == 0
    assert v["sueno"]["promedio_horas"] is None


def test_meta_fija_de_intensidad():
    metas = {**METAS, "minutos_intensidad": {"semanal": 200}}
    assert vista_semana(LUNES, LUNES, [], metas)["intensidad"]["meta"] == 200
    assert vista_semana(LUNES, LUNES, [], METAS)["intensidad"]["meta"] == 150  # respaldo
