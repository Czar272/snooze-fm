"""Ejercicio según el clima y estrés de la semana."""

from snooze.colector_clima import ventanas_ejercicio
from snooze.colector_garmin import estres_de_la_semana
from snooze.datos import sugerencia_ejercicio


def horas(lluvia=0, uv_mediodia=8):
    salida = []
    for h in range(0, 24):
        temp = 14 + max(0, 10 - abs(h - 14))  # fresco temprano, 24 a las 2 p.m.
        uv = uv_mediodia if 10 <= h <= 15 else (2 if 7 <= h <= 17 else 0)
        salida.append({"hora": h, "temp": temp, "lluvia": lluvia, "uv": uv, "codigo": 0})
    return salida


def test_la_mejor_hora_evita_el_sol_fuerte_y_la_noche():
    v = ventanas_ejercicio(horas(), amanecer=6, atardecer=18)
    mejor = v["mejores"][0]
    assert not v["interior"] and mejor["hora"] in (6, 7, 8, 16, 17)
    assert "low UV" in mejor["motivos"] and "daylight" in mejor["motivos"]


def test_si_llueve_todo_el_dia_bajo_techo():
    assert ventanas_ejercicio(horas(lluvia=80), 6, 18) == {"interior": True, "mejores": []}


def test_la_sugerencia_esquiva_el_calendario():
    clima = {
        "ejercicio": {
            "interior": False,
            "mejores": [
                {
                    "hora": 7,
                    "temp": 16,
                    "prob_lluvia": 0,
                    "uv": 1,
                    "motivos": ["dry"],
                    "puntos": 90,
                },
                {
                    "hora": 8,
                    "temp": 17,
                    "prob_lluvia": 0,
                    "uv": 2,
                    "motivos": ["dry"],
                    "puntos": 88,
                },
                {
                    "hora": 17,
                    "temp": 20,
                    "prob_lluvia": 5,
                    "uv": 1,
                    "motivos": ["dry"],
                    "puntos": 80,
                },
            ],
        }
    }
    cal = {"hoy": [{"todo_el_dia": False, "inicio": "07:00", "fin": "07:45"}]}
    s = sugerencia_ejercicio(clima, cal)
    assert s["hora"] == "8 a.m." and s["alternativa"] == "5 p.m."
    assert sugerencia_ejercicio({"ejercicio": {"interior": True}}, None) == {"interior": True}
    assert sugerencia_ejercicio(None, None) is None


def test_estres_de_la_semana():
    dias = [{"estres_promedio": 25}, {"estres_promedio": 31}, {"estres_promedio": 45}]
    assert estres_de_la_semana(dias) == {
        "ayer": 45,
        "promedio_dias_anteriores": 28,
        "diferencia": 17,
    }
    assert estres_de_la_semana([{"estres_promedio": None}]) is None


def test_racha_de_sueno():
    from datetime import date

    from snooze.colector_garmin import noche_cumplida, racha_sueno, racha_sueno_previa

    assert noche_cumplida({"disponible": True, "diferencia_min": -10}) is True  # margen de 15
    assert noche_cumplida({"disponible": True, "diferencia_min": -40}) is False
    assert noche_cumplida({"disponible": False}) is None
    bien = {"disponible": True, "diferencia_min": 5}
    assert racha_sueno(2, bien) == {"actual": 3, "anoche_cumplida": True, "previa": 2}
    assert racha_sueno(4, {"disponible": True, "diferencia_min": -90})["actual"] == 0

    class Api:  # 8 h de sueño las dos últimas noches, 5 h la anterior
        def get_sleep_data(self, d):
            horas = {"2026-12-09": 8, "2026-12-08": 8}.get(d, 5)
            return {
                "dailySleepDTO": {"sleepTimeSeconds": horas * 3600, "sleepNeed": {"actual": 480}}
            }

    metas = {"sueno": {"horas": "garmin"}}
    assert racha_sueno_previa(Api(), date(2026, 12, 9), metas) == 2
