"""Colector de Garmin: convierte las respuestas crudas de Garmin Connect en datos listos
para el guion (JSON simple, en el idioma del código; la locutora los narra en inglés).

- Parte A (cron nocturno): `recolectar_parte_a` → el día de ayer y la semana en curso.
- Parte B (al despertar): `recolectar_sueno` → el sueño de anoche.

Si el reloj no tenía datos, Garmin devuelve null (no 0): aquí se marca `sin_datos`
para que el guion lo diga en vez de reportar "0 pasos". Las cuentas (cuánto falta,
cuánto toca por día) se hacen aquí, no en el modelo.
"""

from datetime import UTC, date, datetime, timedelta

SUENO_HORAS_RESPALDO = 8  # si Garmin no da "sleep need"


# ---------- utilidades ----------


def lunes_de(dia: date) -> date:
    return dia - timedelta(days=dia.weekday())


def _hora(ms_local: int | None) -> str | None:
    """Garmin manda las marcas *Local en ms como si fueran UTC: leerlas así da la hora local."""
    if not ms_local:
        return None
    return datetime.fromtimestamp(ms_local / 1000, tz=UTC).strftime("%H:%M")


def _min(segundos) -> int | None:
    return None if segundos is None else round(segundos / 60)


def _meta(valor, de_garmin):
    """metas.yaml: un número fijo, o "garmin" para usar el valor que da Garmin."""
    return de_garmin if valor == "garmin" else valor


# ---------- transformaciones puras (probadas en tests/test_colector_garmin.py) ----------


def resumir_actividad(a: dict) -> dict:
    distancia = a.get("distance")
    return {
        "tipo": (a.get("activityType") or {}).get("typeKey"),
        "nombre": a.get("activityName"),
        "inicio": (a.get("startTimeLocal") or "")[11:16] or None,
        "minutos": _min(a.get("duration")),
        "km": round(distancia / 1000, 2) if distancia else None,
        "kcal": round(a["calories"]) if a.get("calories") is not None else None,
    }


def fecha_actividad(a: dict) -> str:
    return (a.get("startTimeLocal") or "")[:10]


def resumir_dia(stats: dict, actividades: list[dict], metas: dict) -> dict:
    """Un día completo (normalmente ayer) a partir de get_stats y sus actividades."""
    pasos = stats.get("totalSteps")
    moderados = stats.get("moderateIntensityMinutes")
    vigorosos = stats.get("vigorousIntensityMinutes")
    intensidad = (
        None if moderados is None and vigorosos is None else (moderados or 0) + 2 * (vigorosos or 0)
    )
    meta_pasos = metas["pasos"]["diaria"]
    return {
        "fecha": stats.get("calendarDate"),
        "sin_datos": pasos is None and stats.get("totalKilocalories") is None,
        "pasos": pasos,
        "meta_pasos": meta_pasos,
        "meta_pasos_cumplida": None if pasos is None else pasos >= meta_pasos,
        "km": round(stats["totalDistanceMeters"] / 1000, 2)
        if stats.get("totalDistanceMeters")
        else None,
        "kcal_totales": stats.get("totalKilocalories"),
        "kcal_activas": stats.get("activeKilocalories"),
        "minutos_intensidad": intensidad,  # los vigorosos cuentan doble (regla de Garmin)
        "fc_reposo": stats.get("restingHeartRate"),
        "estres_promedio": stats.get("averageStressLevel"),
        # Estrés y energía (0–100): la locutora los usa cuando aportan algo.
        "estres_max": stats.get("maxStressLevel"),
        "estres_alto_min": _min(stats.get("highStressDuration")),
        "body_battery_max": stats.get("bodyBatteryHighestValue"),
        "body_battery_min": stats.get("bodyBatteryLowestValue"),
        "body_battery_comentario": (stats.get("bodyBatteryDynamicFeedbackEvent") or {}).get(
            "feedbackShortType"
        ),  # p. ej. DAY_STRESSFUL_AND_INACTIVE
        "actividades": [resumir_actividad(a) for a in actividades],
    }


def resumir_semana(dias: list[dict], hoy: date, metas: dict, meta_intensidad_garmin) -> dict:
    """Semana de lunes a domingo que contiene a ayer, con los días ya resumidos (resumir_dia).

    El lunes la semana anterior ya cerró (edición de resumen); los demás días se calcula
    cuánto falta y cuánto toca por día de hoy al domingo.
    """
    ayer = hoy - timedelta(days=1)
    cerrada = hoy.weekday() == 0
    dias_restantes = 0 if cerrada else 7 - hoy.weekday()  # hoy incluido, hasta el domingo
    con_datos = [d for d in dias if not d["sin_datos"]]

    def avance(total, meta, por_dia=True):
        faltan = max(meta - total, 0)
        r = {"total": total, "meta": meta, "faltan": faltan, "cumplida": total >= meta}
        if por_dia:
            r["por_dia_restante"] = (
                round(faltan / dias_restantes) if dias_restantes and faltan else 0
            )
        return r

    kcal = round(sum(d["kcal_totales"] or 0 for d in dias))
    dias_ejercicio = sorted({d["fecha"] for d in dias if d["actividades"]})
    intensidad = sum(d["minutos_intensidad"] or 0 for d in dias)
    meta_int = _meta(metas["minutos_intensidad"]["semanal"], meta_intensidad_garmin)

    return {
        "desde": lunes_de(ayer).isoformat(),
        "hasta": ayer.isoformat(),
        "cerrada": cerrada,
        "dias_restantes": dias_restantes,
        "dias_con_datos": len(con_datos),
        "dias_sin_datos": [d["fecha"] for d in dias if d["sin_datos"]],
        "kcal": avance(kcal, metas["calorias"]["semanal"]),
        "dias_ejercicio": {
            **avance(len(dias_ejercicio), metas["ejercicio"]["dias_por_semana"], por_dia=False),
            "fechas": dias_ejercicio,
            "posible": len(dias_ejercicio) + dias_restantes
            >= metas["ejercicio"]["dias_por_semana"],
        },
        "minutos_intensidad": avance(intensidad, meta_int) if meta_int else None,
        "pasos": {
            "dias_meta_cumplida": sum(1 for d in con_datos if d["meta_pasos_cumplida"]),
            "promedio": round(sum(d["pasos"] for d in con_datos) / len(con_datos))
            if con_datos
            else None,
            "mejor_dia": _mejor_dia(con_datos),
        },
    }


def _mejor_dia(dias: list[dict]) -> dict | None:
    if not dias:
        return None
    d = max(dias, key=lambda d: d["pasos"])
    return {
        "fecha": d["fecha"],
        "dia_semana": date.fromisoformat(d["fecha"]).strftime("%A"),
        "pasos": d["pasos"],
    }


DIAS_RACHA = 60


def racha_pasos(diarios: list[dict], meta: int, ayer: date) -> dict:
    """Días seguidos (hasta ayer) cumpliendo la meta de pasos, y la mejor racha de la ventana.
    Un día sin datos o que falta en la lista corta la racha."""
    pasos = {d["calendarDate"]: d.get("totalSteps") for d in diarios}
    dias = [ayer - timedelta(days=i) for i in range(DIAS_RACHA - 1, -1, -1)]  # del más viejo a ayer
    cumple = [(pasos.get(d.isoformat()) or 0) >= meta for d in dias]
    mejor = actual = 0
    for c in cumple:
        actual = actual + 1 if c else 0
        mejor = max(mejor, actual)
    return {"actual": actual, "mejor_ultimos_60_dias": mejor, "meta": meta}


NOCHES_RACHA = 21  # hasta cuántas noches hacia atrás se cuenta la racha de sueño
MARGEN_SUENO_MIN = 15  # dormir hasta 15 min menos de lo necesario cuenta como cumplido


def noche_cumplida(sueno: dict) -> bool | None:
    """¿Durmió lo que necesitaba? None si esa noche no hay datos."""
    if not sueno.get("disponible") or sueno.get("diferencia_min") is None:
        return None
    return sueno["diferencia_min"] >= -MARGEN_SUENO_MIN


def racha_sueno_previa(api, ultima_noche: date, metas: dict) -> int | None:
    """Noches seguidas cumpliendo la meta de sueño, contando hacia atrás desde la que
    terminó la mañana de `ultima_noche`. Se calcula de noche (parte A); la B le suma la
    de anoche. Una noche sin datos corta la racha."""
    noches = 0
    for i in range(NOCHES_RACHA):
        d = ultima_noche - timedelta(days=i)
        try:
            crudo = api.get_sleep_data(d.isoformat()) or {}
        except Exception:  # noqa: BLE001 — sin la racha, el programa sale igual
            return None if noches == 0 else noches
        if not noche_cumplida(resumir_sueno(crudo, metas)):
            break
        noches += 1
    return noches


def racha_sueno(previa: int | None, anoche: dict) -> dict:
    """La racha con la noche de hoy: si anoche cumplió, previa + 1; si no, se corta."""
    cumplida = noche_cumplida(anoche)
    return {
        "actual": (previa or 0) + 1 if cumplida else 0,
        "anoche_cumplida": cumplida,
        "previa": previa,
    }


def resumir_sueno(crudo: dict, metas: dict) -> dict:
    """Sueño de anoche a partir de get_sleep_data(fecha en que despiertas)."""
    dto = crudo.get("dailySleepDTO") or {}
    necesidad = dto.get("sleepNeed") or {}
    necesidad_min = necesidad.get("actual") or necesidad.get("baseline")
    meta_horas = _meta(
        metas["sueno"]["horas"],
        round(necesidad_min / 60, 2) if necesidad_min else SUENO_HORAS_RESPALDO,
    )
    dormido = dto.get("sleepTimeSeconds")
    if not dormido:
        return {"disponible": False, "meta_horas": meta_horas}

    puntajes = dto.get("sleepScores") or {}
    general = puntajes.get("overall") or {}
    minutos = _min(dormido)
    return {
        "disponible": True,
        "confirmado": bool(dto.get("sleepWindowConfirmed")),
        "horas": round(dormido / 3600, 2),
        "minutos": minutos,
        "meta_horas": meta_horas,
        "diferencia_min": minutos - round(meta_horas * 60),
        "puntaje": general.get("value"),
        "calificacion": general.get("qualifierKey"),  # EXCELLENT / GOOD / FAIR / POOR
        "se_durmio": _hora(dto.get("sleepStartTimestampLocal")),
        "desperto": _hora(dto.get("sleepEndTimestampLocal")),
        "profundo_min": _min(dto.get("deepSleepSeconds")),
        "ligero_min": _min(dto.get("lightSleepSeconds")),
        "rem_min": _min(dto.get("remSleepSeconds")),
        "despierto_min": _min(dto.get("awakeSleepSeconds")),
        "despertares": dto.get("awakeCount"),
        "body_battery_recargada": crudo.get("bodyBatteryChange"),
        "fc_reposo": crudo.get("restingHeartRate"),
    }


# ---------- consultas a Garmin (api = garminconnect.Garmin con sesión) ----------


def recolectar_parte_a(api, hoy: date, metas: dict) -> dict:
    """Ayer y la semana (lunes→ayer). Pensado para el cron nocturno de la parte A."""
    ayer = hoy - timedelta(days=1)
    lunes = lunes_de(ayer)
    actividades = api.get_activities_by_date(lunes.isoformat(), ayer.isoformat()) or []

    dias, meta_int_garmin = [], None
    d = lunes
    while d <= ayer:
        stats = api.get_stats(d.isoformat()) or {"calendarDate": d.isoformat()}
        stats.setdefault("calendarDate", d.isoformat())
        meta_int_garmin = stats.get("intensityMinutesGoal") or meta_int_garmin
        del_dia = [a for a in actividades if fecha_actividad(a) == d.isoformat()]
        dias.append(resumir_dia(stats, del_dia, metas))
        d += timedelta(days=1)

    diarios = (
        api.get_daily_steps((ayer - timedelta(days=DIAS_RACHA - 1)).isoformat(), ayer.isoformat())
        or []
    )
    return {
        "fecha": hoy.isoformat(),
        "ayer": dias[-1],
        "estres_semana": estres_de_la_semana(dias),
        "semana": resumir_semana(dias, hoy, metas, meta_int_garmin),
        "racha_pasos": racha_pasos(diarios, metas["pasos"]["diaria"], ayer),
        "racha_sueno_previa": racha_sueno_previa(api, ayer, metas),
    }


DIAS_A_RECALCULAR = 3  # Garmin termina de sincronizar con retraso: se rehacen los últimos días


def recolectar_dias(api, hoy: date, metas: dict, n: int = DIAS_A_RECALCULAR) -> list[dict]:
    """Los `n` días anteriores a hoy con datos definitivos, para el historial y las
    gráficas de la app: la actividad de cada día y el sueño de la noche que terminó
    esa mañana (la ficha del programa se congela a las 2:17 y puede estar incompleta)."""
    desde = hoy - timedelta(days=n)
    actividades = (
        api.get_activities_by_date(desde.isoformat(), (hoy - timedelta(days=1)).isoformat()) or []
    )
    dias = []
    for i in range(n, 0, -1):
        d = (hoy - timedelta(days=i)).isoformat()
        stats = api.get_stats(d) or {}
        stats.setdefault("calendarDate", d)
        dias.append(
            {
                "fecha": d,
                "actividad": resumir_dia(
                    stats, [a for a in actividades if fecha_actividad(a) == d], metas
                ),
                "sueno": resumir_sueno(api.get_sleep_data(d) or {}, metas),
                "meta_intensidad_garmin": stats.get("intensityMinutesGoal"),
            }
        )
    return dias


def estres_de_la_semana(dias: list[dict]) -> dict | None:
    """El estrés de ayer comparado con el resto de la semana (para decir "más que de
    costumbre"). Garmin: 0–25 descanso, 26–50 bajo, 51–75 medio, 76–100 alto."""
    if not dias:
        return None
    ayer = dias[-1].get("estres_promedio")
    antes = [d["estres_promedio"] for d in dias[:-1] if d.get("estres_promedio") is not None]
    if ayer is None and not antes:
        return None
    promedio = round(sum(antes) / len(antes)) if antes else None
    return {
        "ayer": ayer,
        "promedio_dias_anteriores": promedio,
        "diferencia": None if ayer is None or promedio is None else ayer - promedio,
    }


def recolectar_sueno(api, hoy: date, metas: dict) -> dict:
    sueno = resumir_sueno(api.get_sleep_data(hoy.isoformat()) or {}, metas)
    try:  # la Body Battery con la que despertó (una consulta más, rápida)
        sueno["body_battery_al_despertar"] = (api.get_stats(hoy.isoformat()) or {}).get(
            "bodyBatteryAtWakeTime"
        )
    except Exception:  # noqa: BLE001 — sin ella, el reporte de sueño sale igual
        sueno["body_battery_al_despertar"] = None
    return sueno
