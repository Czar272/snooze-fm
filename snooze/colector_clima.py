"""Colector de clima: pronóstico del día con Open-Meteo (gratis, sin llave).

Devuelve el día en tres bloques (mañana, tarde, noche) para que la locutora pueda decir
algo útil ("lleva sombrilla en la tarde", "buena mañana para correr"). Las descripciones
del cielo van en inglés porque la locutora habla en inglés. Temperaturas en °C.

Ojo: el weather_code diario de Open-Meteo es el *peor* del día (sale "drizzle" con 2 % de
probabilidad); por eso la lluvia se decide por probabilidad, y el cielo de cada bloque por
el código más frecuente de sus horas.
"""

from collections import Counter

import requests

URL = "https://api.open-meteo.com/v1/forecast"
LLUVIA_PROBABLE = 40  # % a partir del cual se avisa de lluvia

# Códigos WMO (https://open-meteo.com/en/docs) → descripción corta en inglés
CIELO = {
    0: "clear sky",
    1: "mostly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "freezing fog",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    56: "freezing drizzle",
    57: "freezing drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    66: "freezing rain",
    67: "freezing rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    77: "snow grains",
    80: "light showers",
    81: "showers",
    82: "violent showers",
    85: "snow showers",
    86: "snow showers",
    95: "thunderstorm",
    96: "thunderstorm with hail",
    99: "thunderstorm with hail",
}

BLOQUES = {"manana": range(6, 12), "tarde": range(12, 18), "noche": range(18, 22)}

# Ventana para hacer ejercicio afuera: horas entre las 5 a.m. y las 9 p.m., puntuadas por
# temperatura cómoda, poca lluvia, UV bajo y luz de día. El calendario se cruza después.
HORAS_EJERCICIO = range(5, 21)
TEMP_COMODA = (12, 23)
LLUVIA_INTERIOR = 60  # si todas las horas tienen al menos esto, mejor bajo techo


def puntuar_hora(h: dict, amanecer: int, atardecer: int) -> tuple[float, list[str]]:
    """Qué tan buena es una hora para salir a moverse (más alto = mejor) y por qué."""
    puntos, motivos = 100.0, []
    lluvia, temp, uv = h["lluvia"] or 0, h["temp"], h.get("uv") or 0
    puntos -= lluvia * 1.2
    if lluvia < 20:
        motivos.append("dry")
    bajo, alto = TEMP_COMODA
    if temp < bajo:
        puntos -= (bajo - temp) * 4
    elif temp > alto:
        puntos -= (temp - alto) * 5
    else:
        motivos.append("comfortable temperature")
    if uv >= 6:
        puntos -= (uv - 5) * 6
    elif uv < 3:
        motivos.append("low UV")
    if h["hora"] < amanecer or h["hora"] >= atardecer:
        puntos -= 25  # de noche: se puede, pero peor
    else:
        motivos.append("daylight")
    return puntos, motivos


def ventanas_ejercicio(por_hora: list[dict], amanecer: int, atardecer: int, n: int = 10) -> dict:
    """Las mejores horas para hacer ejercicio afuera, ordenadas, o "interior" si llueve
    todo el día."""
    candidatas = [h for h in por_hora if h["hora"] in HORAS_EJERCICIO]
    if not candidatas:
        return {"interior": False, "mejores": []}
    if all((h["lluvia"] or 0) >= LLUVIA_INTERIOR for h in candidatas):
        return {"interior": True, "mejores": []}
    puntuadas = []
    for h in candidatas:
        puntos, motivos = puntuar_hora(h, amanecer, atardecer)
        puntuadas.append(
            {
                "hora": h["hora"],
                "temp": round(h["temp"]),
                "prob_lluvia": h["lluvia"] or 0,
                "uv": round(h.get("uv") or 0, 1),
                "motivos": motivos,
                "puntos": round(puntos),
            }
        )
    puntuadas.sort(key=lambda x: (-x["puntos"], x["hora"]))
    return {"interior": False, "mejores": puntuadas[:n]}


def resumir_clima(datos: dict, ciudad: str) -> dict:
    diario, horas = datos["daily"], datos["hourly"]
    por_hora = [
        {"hora": int(t[11:13]), "temp": temp, "lluvia": prob, "codigo": cod, "uv": uv}
        for t, temp, prob, cod, uv in zip(
            horas["time"],
            horas["temperature_2m"],
            horas["precipitation_probability"],
            horas["weather_code"],
            horas.get("uv_index") or [None] * len(horas["time"]),
            strict=False,
        )
    ]

    bloques = {}
    for nombre, rango in BLOQUES.items():
        hs = [h for h in por_hora if h["hora"] in rango]
        if not hs:
            continue
        codigo = Counter(h["codigo"] for h in hs).most_common(1)[0][0]
        prob = max((h["lluvia"] or 0) for h in hs)
        bloques[nombre] = {
            "cielo": CIELO.get(codigo, "unknown"),
            "temp_min": round(min(h["temp"] for h in hs)),
            "temp_max": round(max(h["temp"] for h in hs)),
            "prob_lluvia": prob,
            "lluvia_probable": prob >= LLUVIA_PROBABLE,
        }

    horas_lluvia = [h["hora"] for h in por_hora if (h["lluvia"] or 0) >= LLUVIA_PROBABLE]
    return {
        "ciudad": ciudad,
        "fecha": diario["time"][0],
        "temp_min": round(diario["temperature_2m_min"][0]),
        "temp_max": round(diario["temperature_2m_max"][0]),
        "prob_lluvia_max": diario["precipitation_probability_max"][0],
        "lluvia_mm": diario["precipitation_sum"][0],
        "horas_con_lluvia_probable": horas_lluvia,  # horas locales (0–23)
        "uv_max": round(diario["uv_index_max"][0], 1),
        "amanecer": diario["sunrise"][0][11:16],
        "atardecer": diario["sunset"][0][11:16],
        "bloques": bloques,
        "ejercicio": ventanas_ejercicio(
            por_hora, int(diario["sunrise"][0][11:13]), int(diario["sunset"][0][11:13])
        ),
    }


def recolectar_clima(cfg: dict, dia=None) -> dict:
    """cfg = config()  (usa cfg["clima"] y cfg["zona_horaria"]). Pronóstico de hoy, o de
    `dia` (p. ej. mañana, para elegir la canción la noche anterior)."""
    clima = cfg["clima"]
    fechas = {"start_date": dia.isoformat(), "end_date": dia.isoformat()} if dia else {}
    r = requests.get(
        URL,
        timeout=20,
        params={
            "latitude": clima["latitud"],
            "longitude": clima["longitud"],
            "timezone": cfg["zona_horaria"],
            **({} if dia else {"forecast_days": 1}),
            **fechas,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,"
            "precipitation_sum,weather_code,uv_index_max,sunrise,sunset",
            "hourly": "temperature_2m,precipitation_probability,weather_code,uv_index",
        },
    )
    r.raise_for_status()
    return resumir_clima(r.json(), clima["ciudad"])
