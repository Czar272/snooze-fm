from snooze.colector_clima import resumir_clima


def datos(lluvia_tarde=10, codigo_tarde=2):
    horas = [f"2026-12-08T{h:02d}:00" for h in range(24)]
    return {
        "daily": {
            "time": ["2026-12-08"],
            "temperature_2m_max": [25.1],
            "temperature_2m_min": [14.8],
            "precipitation_probability_max": [max(lluvia_tarde, 2)],
            "precipitation_sum": [0.2],
            "weather_code": [51],
            "uv_index_max": [7.36],
            "sunrise": ["2026-12-08T06:15"],
            "sunset": ["2026-12-08T17:32"],
        },
        "hourly": {
            "time": horas,
            "temperature_2m": [15 + h * 0.4 for h in range(24)],
            "precipitation_probability": [lluvia_tarde if 12 <= h < 18 else 0 for h in range(24)],
            "weather_code": [codigo_tarde if 12 <= h < 18 else 1 for h in range(24)],
        },
    }


def test_dia_seco():
    c = resumir_clima(datos(), "Ciudad de Guatemala")
    assert (c["temp_min"], c["temp_max"], c["uv_max"]) == (15, 25, 7.4)
    assert (c["amanecer"], c["atardecer"]) == ("06:15", "17:32")
    assert c["horas_con_lluvia_probable"] == []
    assert c["bloques"]["manana"]["cielo"] == "mostly clear"  # no el "drizzle" del código diario
    assert c["bloques"]["tarde"]["lluvia_probable"] is False


def test_lluvia_en_la_tarde():
    c = resumir_clima(datos(lluvia_tarde=70, codigo_tarde=63), "Ciudad de Guatemala")
    assert c["horas_con_lluvia_probable"] == list(range(12, 18))
    assert c["bloques"]["tarde"] == {
        "cielo": "rain",
        "temp_min": 20,
        "temp_max": 22,
        "prob_lluvia": 70,
        "lluvia_probable": True,
    }
    assert c["bloques"]["manana"]["lluvia_probable"] is False
