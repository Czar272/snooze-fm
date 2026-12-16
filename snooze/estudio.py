"""Studio: el estado del sistema para la app (cómo salió el programa, costos y avisos).

Todo sale de lo que ya se guarda: las fichas del día (origen, hora, avisos, uso de
Claude, texto leído), las corridas de GitHub Actions y la fecha de los tokens de Garmin.
Los costos son estimados con la tabla de precios de config.yaml.
"""

from datetime import date, datetime, timedelta

ORIGENES = {
    "scheduler": "Cloud Scheduler",
    "github-cron": "GitHub schedule",
    "alarma": "Your alarm",
    "app": "Snooze FM app",
    "rebuild": "Rebuild",
    "respaldo": "Morning backup",
    "manual": "Manual run",
}
GARMIN_SIN_RENOVAR_DIAS = 3  # los tokens se renuevan en cada corrida: más es raro


def _parte(ficha: dict, nombre: str) -> dict:
    return (ficha or {}).get(nombre) or {}


def costo_de_ficha(ficha: dict, precios: dict) -> dict:
    """Costo estimado de un día: Claude (tokens de cada guion) y voz (caracteres leídos)."""
    claude, caracteres = 0.0, 0
    for nombre in ("parte_a", "parte_b"):
        p = _parte(ficha, nombre)
        guion = p.get("guion") or {}
        uso = guion.get("_uso") or {}
        modelo = uso.get("modelo") or ""
        tarifa = next((v for k, v in precios["claude"].items() if modelo.startswith(k)), None)
        if tarifa and uso.get("entrada") is not None:
            claude += uso["entrada"] / 1e6 * tarifa[0] + uso.get("salida", 0) / 1e6 * tarifa[1]
        caracteres += len(guion.get("guion") or "")
    voz = caracteres / 1e6 * precios["tts_por_millon_caracteres"]
    return {"claude": round(claude, 4), "voz": round(voz, 4), "caracteres": caracteres}


def costos(fichas: list[dict], hoy: date, precios: dict) -> dict:
    """Hoy y el mes en curso. La voz del mes descuenta el millón de caracteres gratis."""
    por_dia = {f.get("fecha"): costo_de_ficha(f, precios) for f in fichas}
    mes = [c for d, c in por_dia.items() if d and d[:7] == hoy.isoformat()[:7]]
    caracteres = sum(c["caracteres"] for c in mes)
    cobrables = max(0, caracteres - precios.get("tts_caracteres_gratis_mes", 0))
    claude_mes = sum(c["claude"] for c in mes)
    voz_mes = cobrables / 1e6 * precios["tts_por_millon_caracteres"]
    de_hoy = por_dia.get(hoy.isoformat()) or {"claude": 0.0, "voz": 0.0, "caracteres": 0}
    return {
        "hoy": {**de_hoy, "total": round(de_hoy["claude"] + de_hoy["voz"], 4)},
        "mes": {
            "claude": round(claude_mes, 2),
            "voz": round(voz_mes, 2),
            "total": round(claude_mes + voz_mes, 2),
            "dias": len(mes),
            "caracteres": caracteres,
            "caracteres_gratis": precios.get("tts_caracteres_gratis_mes", 0),
        },
    }


def resumen_parte(p: dict) -> dict | None:
    if not p:
        return None
    guion = p.get("guion") or {}
    datos = p.get("datos") or {}
    return {
        "generada": p.get("generada"),
        "origen": p.get("origen"),
        "origen_texto": ORIGENES.get(p.get("origen") or "", None),
        "segundos": p.get("segundos"),
        "avisos": p.get("avisos") or datos.get("errores") or [],
        "respaldo_guion": bool((guion.get("_uso") or {}).get("respaldo")),
        "sueno_disponible": (datos.get("sueno") or {}).get("disponible")
        if "sueno" in datos
        else None,
    }


def avisos(
    ficha_hoy: dict | None, corridas: list[dict], garmin_renovado: str | None, ahora: datetime
) -> list[dict]:
    """Lo que conviene revisar, de lo más grave a lo menos. nivel: error / aviso / info."""
    salida: list[dict] = []
    a, b = _parte(ficha_hoy, "parte_a"), _parte(ficha_hoy, "parte_b")
    # La A sale de madrugada (2:15): después de las 4 ya debería estar.
    if not a and ahora.hour >= 4:
        salida.append({"nivel": "error", "texto": "No show was generated last night yet."})
    if a.get("origen") == "respaldo":
        salida.append(
            {
                "nivel": "aviso",
                "texto": "Last night's run never happened: the morning backup made the show.",
            }
        )
    todos = [*(a.get("avisos") or []), *(b.get("avisos") or [])]
    if any("sesion_garmin" in x or x.startswith("garmin") for x in todos):
        salida.append(
            {
                "nivel": "error",
                "texto": "Garmin didn't answer: the session may need a new login.",
            }
        )
    if any(x.startswith(("playlist", "candidatas")) for x in todos):
        salida.append(
            {
                "nivel": "error",
                "texto": "The Wake Up playlist couldn't be read: check its ID in config.yaml.",
            }
        )
    if any("guion de respaldo" in x for x in todos):
        salida.append(
            {"nivel": "aviso", "texto": "Claude failed once: the short backup script was used."}
        )
    otros = [
        x
        for x in todos
        if not x.startswith(("garmin", "sesion_garmin", "playlist", "candidatas"))
        and "guion de respaldo" not in x
        and "no había parte A" not in x
    ]
    for x in otros:
        salida.append({"nivel": "aviso", "texto": x})
    if b and ((b.get("datos") or {}).get("sueno") or {}).get("disponible") is False:
        salida.append(
            {"nivel": "info", "texto": "Your watch hadn't synced your sleep when you woke up."}
        )
    if garmin_renovado:
        renovado = datetime.fromisoformat(garmin_renovado)
        if ahora.astimezone(renovado.tzinfo) - renovado > timedelta(days=GARMIN_SIN_RENOVAR_DIAS):
            salida.append(
                {
                    "nivel": "aviso",
                    "texto": f"The Garmin session hasn't renewed in {GARMIN_SIN_RENOVAR_DIAS}+ days.",
                }
            )
    semana = (ahora - timedelta(days=7)).isoformat()
    fallidas = [
        c
        for c in corridas
        if c.get("resultado") == "failure" and (c.get("creada") or "") >= semana[:10]
    ]
    if fallidas:
        n = len(fallidas)
        salida.append(
            {
                "nivel": "info",
                "texto": f"{n} run{'s' if n > 1 else ''} ended with warnings this week "
                "(GitHub emailed you the details).",
            }
        )
    orden = {"error": 0, "aviso": 1, "info": 2}
    return sorted(salida, key=lambda x: orden[x["nivel"]])


def vista_estudio(
    hoy: date,
    ahora: datetime,
    ficha_hoy: dict | None,
    fichas_mes: list[dict],
    corridas: list[dict] | None,
    garmin_renovado: str | None,
    precios: dict,
) -> dict:
    return {
        "fecha": hoy.isoformat(),
        "noche": {
            "parte_a": resumen_parte(_parte(ficha_hoy, "parte_a")),
            "parte_b": resumen_parte(_parte(ficha_hoy, "parte_b")),
        },
        "costos": costos(fichas_mes, hoy, precios),
        "corridas": corridas,  # None = sin token de GitHub
        "garmin_renovado": garmin_renovado,
        "avisos": avisos(ficha_hoy, corridas or [], garmin_renovado, ahora),
    }
