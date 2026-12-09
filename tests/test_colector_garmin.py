from datetime import date

from snooze.colector_garmin import (
    lunes_de,
    racha_pasos,
    recolectar_dias,
    recolectar_parte_a,
    resumir_dia,
    resumir_semana,
    resumir_sueno,
)

METAS = {
    "pasos": {"diaria": 10000},
    "calorias": {"tipo": "totales", "semanal": 21000},
    "ejercicio": {"dias_por_semana": 4},
    "minutos_intensidad": {"semanal": "garmin"},
    "sueno": {"horas": "garmin"},
}


def stats(fecha, pasos=8000, kcal=3000, moderados=10, vigorosos=5):
    return {
        "calendarDate": fecha,
        "totalSteps": pasos,
        "totalKilocalories": kcal,
        "activeKilocalories": 500,
        "moderateIntensityMinutes": moderados,
        "vigorousIntensityMinutes": vigorosos,
        "totalDistanceMeters": 6400,
        "intensityMinutesGoal": 150,
    }


def actividad(fecha_hora, tipo="running", segundos=1800, metros=5000, kcal=300):
    return {
        "startTimeLocal": fecha_hora,
        "activityType": {"typeKey": tipo},
        "duration": segundos,
        "distance": metros,
        "calories": kcal,
        "activityName": "Run",
    }


SIN_DATOS = {
    "calendarDate": "2026-12-09",
    "totalSteps": None,
    "totalKilocalories": None,
    "moderateIntensityMinutes": None,
    "vigorousIntensityMinutes": None,
}


def test_lunes_de():
    assert lunes_de(date(2026, 12, 13)) == date(2026, 12, 7)  # domingo
    assert lunes_de(date(2026, 12, 7)) == date(2026, 12, 7)


def test_dia_con_datos_y_actividad():
    d = resumir_dia(stats("2026-12-07", pasos=10500), [actividad("2026-12-07 17:05:00")], METAS)
    assert d["sin_datos"] is False
    assert d["meta_pasos_cumplida"] is True
    assert d["minutos_intensidad"] == 20  # 10 + 2*5
    assert d["actividades"] == [
        {
            "tipo": "running",
            "nombre": "Run",
            "inicio": "17:05",
            "minutos": 30,
            "km": 5.0,
            "kcal": 300,
        }
    ]


def test_dia_sin_datos_no_es_cero():
    d = resumir_dia(SIN_DATOS, [], METAS)
    assert d["sin_datos"] is True
    assert d["pasos"] is None and d["meta_pasos_cumplida"] is None
    assert d["minutos_intensidad"] is None


def test_semana_a_mitad_calcula_lo_que_falta():
    # hoy jueves 10: semana = lunes 7, martes 8, miércoles 9 (sin datos)
    dias = [
        resumir_dia(stats("2026-12-07"), [actividad("2026-12-07 07:00:00")], METAS),
        resumir_dia(stats("2026-12-08", pasos=12000), [], METAS),
        resumir_dia(SIN_DATOS, [], METAS),
    ]
    s = resumir_semana(dias, date(2026, 12, 10), METAS, 150)
    assert (s["desde"], s["hasta"], s["cerrada"]) == ("2026-12-07", "2026-12-09", False)
    assert s["dias_restantes"] == 4  # jueves a domingo
    assert s["dias_sin_datos"] == ["2026-12-09"]
    assert s["kcal"] == {
        "total": 6000,
        "meta": 21000,
        "faltan": 15000,
        "cumplida": False,
        "por_dia_restante": 3750,
    }
    assert s["dias_ejercicio"]["total"] == 1 and s["dias_ejercicio"]["posible"] is True
    assert s["minutos_intensidad"]["total"] == 40 and s["minutos_intensidad"]["meta"] == 150
    assert s["pasos"] == {
        "dias_meta_cumplida": 1,
        "promedio": 10000,
        "mejor_dia": {"fecha": "2026-12-08", "dia_semana": "Tuesday", "pasos": 12000},
    }


def test_lunes_resume_la_semana_cerrada():
    dias = [resumir_dia(stats(f"2026-12-{d:02d}"), [], METAS) for d in range(7, 14)]
    s = resumir_semana(dias, date(2026, 12, 14), METAS, 150)
    assert s["cerrada"] is True and s["dias_restantes"] == 0
    assert s["kcal"]["cumplida"] is True and s["kcal"]["por_dia_restante"] == 0
    assert s["dias_ejercicio"]["posible"] is False


def test_meta_fija_de_intensidad_ignora_garmin():
    metas = {**METAS, "minutos_intensidad": {"semanal": 200}}
    s = resumir_semana([resumir_dia(stats("2026-12-07"), [], metas)], date(2026, 12, 8), metas, 150)
    assert s["minutos_intensidad"]["meta"] == 200


def test_sueno_completo():
    crudo = {
        "dailySleepDTO": {
            "sleepTimeSeconds": 25200,
            "deepSleepSeconds": 4440,
            "lightSleepSeconds": 15000,
            "remSleepSeconds": 5760,
            "awakeSleepSeconds": 600,
            "awakeCount": 1,
            "sleepStartTimestampLocal": 1796600000000 - (1796600000000 % 86400000) + 23 * 3600000,
            "sleepEndTimestampLocal": 1796600000000 - (1796600000000 % 86400000) + 30 * 3600000,
            "sleepWindowConfirmed": True,
            "sleepScores": {"overall": {"value": 81, "qualifierKey": "GOOD"}},
            "sleepNeed": {"baseline": 480, "actual": 450},
        },
        "bodyBatteryChange": 60,
        "restingHeartRate": 54,
    }
    s = resumir_sueno(crudo, METAS)
    assert s["disponible"] and s["confirmado"]
    assert s["horas"] == 7.0 and s["meta_horas"] == 7.5 and s["diferencia_min"] == -30
    assert (s["se_durmio"], s["desperto"]) == ("23:00", "06:00")
    assert (s["puntaje"], s["calificacion"]) == (81, "GOOD")


def test_sueno_no_disponible_conserva_la_meta():
    s = resumir_sueno(
        {"dailySleepDTO": {"sleepTimeSeconds": None, "sleepNeed": {"actual": 480}}}, METAS
    )
    assert s == {"disponible": False, "meta_horas": 8.0}
    assert resumir_sueno({}, METAS) == {"disponible": False, "meta_horas": 8}


class ApiFalsa:
    def get_activities_by_date(self, desde, hasta):
        return [actividad("2026-12-08 06:30:00")]

    def get_stats(self, fecha):
        return stats(fecha)

    def get_sleep_data(self, fecha):
        return {}

    def get_daily_steps(self, desde, hasta):
        return [
            {"calendarDate": "2026-12-07", "totalSteps": 11000},
            {"calendarDate": "2026-12-08", "totalSteps": 10500},
        ]


def test_recolectar_parte_a_martes():
    r = recolectar_parte_a(ApiFalsa(), date(2026, 12, 9), METAS)
    assert r["ayer"]["fecha"] == "2026-12-08" and len(r["ayer"]["actividades"]) == 1
    assert (r["semana"]["desde"], r["semana"]["hasta"]) == ("2026-12-07", "2026-12-08")
    assert r["semana"]["dias_ejercicio"]["fechas"] == ["2026-12-08"]
    assert r["racha_pasos"] == {"actual": 2, "mejor_ultimos_60_dias": 2, "meta": 10000}


def test_racha_pasos_se_corta_con_dias_sin_datos():
    def d(dia, pasos):
        return {"calendarDate": f"2026-12-{dia:02d}", "totalSteps": pasos}

    diarios = [
        d(1, 12000),
        d(2, 12000),
        d(3, 12000),
        d(4, 5000),
        d(5, 11000),
        d(6, None),
        d(7, 10000),
        d(8, 10001),
    ]  # el 6 sin datos
    assert racha_pasos(diarios, 10000, date(2026, 12, 8)) == {
        "actual": 2,
        "mejor_ultimos_60_dias": 3,
        "meta": 10000,
    }
    assert (
        racha_pasos(diarios[:-1], 10000, date(2026, 12, 8))["actual"] == 0
    )  # el 8 falta en la lista


def test_recolectar_dias_los_tres_anteriores():
    dias = recolectar_dias(ApiFalsa(), date(2026, 12, 9), METAS)
    assert [d["fecha"] for d in dias] == ["2026-12-06", "2026-12-07", "2026-12-08"]
    assert len(dias[-1]["actividad"]["actividades"]) == 1  # la del 8 cae en su día
    assert dias[0]["actividad"]["actividades"] == []
    assert dias[0]["sueno"]["disponible"] is False
