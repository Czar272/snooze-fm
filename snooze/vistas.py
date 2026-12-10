"""Lo que la app muestra de cada día, armado a partir de la ficha, el manifiesto y los votos.

Funciones puras (sin nube) para poder probarlas; la API les pasa lo que lee del bucket.
"""

from datetime import date, timedelta

AUDIOS = ("parte_a", "parte_b", "salida")
META_INTENSIDAD_RESPALDO = 150  # si Garmin no dio su meta semanal


def _sin_vacios(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "", [], {})}


def vista_dia(
    fecha: str,
    ficha: dict | None,
    manifiesto: dict | None,
    votos: dict[str, str],
    url_audio,
) -> dict | None:
    """La vista de un día, o None si ese día no hubo programa.

    `url_audio(nombre)` da la URL de la copia con fecha (AAAA-MM-DD/parte_a.mp3...);
    `manifiesto` solo se usa si es del mismo día (la canción que eligió la B, si no hubo A).
    """
    ficha = ficha or {}
    a, b = ficha.get("parte_a") or {}, ficha.get("parte_b") or {}
    if not a and not b:
        return None
    datos_a, guion_a = a.get("datos") or {}, a.get("guion") or {}
    datos_b, guion_b = b.get("datos") or {}, b.get("guion") or {}

    elegida = a.get("cancion")
    m = manifiesto or {}
    if elegida is None and m.get("parte_b_fecha") == fecha and m.get("cancion"):
        c = m["cancion"]
        elegida = {**c, "id": c["url"].split("v=")[-1]}
    cancion = None
    if elegida:
        cancion = _sin_vacios(
            {
                "id": elegida.get("id"),
                "titulo": elegida.get("titulo"),
                "artista": elegida.get("artista"),
                "url": elegida.get("url")
                or f"https://music.youtube.com/watch?v={elegida.get('id')}",
                "duracion_s": elegida.get("duracion_s"),
                # Las canciones de antes no guardaban la portada: la miniatura del video.
                "portada": elegida.get("portada")
                or f"https://i.ytimg.com/vi/{elegida.get('id')}/hqdefault.jpg",
                "por_que": guion_a.get("por_que_cancion"),
                "voto": votos.get(elegida.get("id")),
            }
        )

    audios = {}
    if a:
        audios["parte_a"] = url_audio("parte_a.mp3")
    if b:
        audios["parte_b"] = url_audio("parte_b.mp3")
        audios["salida"] = url_audio("salida.mp3")

    return _sin_vacios(
        {
            "fecha": fecha,
            "edicion": datos_a.get("edicion"),
            "voz": a.get("voz") or m.get("voz"),
            "copiloto": a.get("copiloto")
            or (m.get("copiloto") if m.get("fecha") == fecha else None),
            "audios": audios,
            "cancion": cancion,
            # Qué tema suena en cada segundo de cada audio (solo programas desde 2026-12-10).
            "linea": _sin_vacios(
                {
                    "parte_a": a.get("linea"),
                    "parte_b": b.get("linea"),
                    "salida": b.get("linea_salida"),
                }
            ),
            "guion": _sin_vacios(
                {"parte_a": guion_a.get("guion"), "parte_b": guion_b.get("guion")}
            ),
            "sueno": datos_b.get("sueno"),
            "racha_sueno": datos_b.get("racha_sueno"),
            "conclusion_sueno": guion_b.get("conclusion_sueno"),
            "consejo": guion_b.get("consejo"),
            "garmin": datos_a.get("garmin"),
            "clima": datos_a.get("clima"),
            "ejercicio": datos_a.get("sugerencia_ejercicio"),
            "calendario": datos_a.get("calendario"),
            "palabra": datos_a.get("palabra_del_dia"),
            "efemeride": a.get("efemeride"),
            "dato_curioso": guion_a.get("dato_curioso") or guion_b.get("dato_curioso"),
            "errores": (datos_a.get("errores") or []) + (datos_b.get("errores") or []),
        }
    )


def _meta_fija(valor, respaldo):
    """metas.yaml dice un número o "garmin" (entonces se usa lo que dio Garmin)."""
    return respaldo if valor == "garmin" else valor


def vista_semana(lunes: date, hoy: date, docs: list[dict], metas: dict) -> dict:
    """La semana (lunes a domingo) para la pestaña Progress, a partir de dias/*.json.

    `hoy` decide qué días ya pasaron: hoy mismo todavía no tiene datos definitivos
    (se escriben de madrugada), así que cuenta como "en curso".
    """
    por_fecha = {d["fecha"]: d for d in docs}
    meta_pasos = metas["pasos"]["diaria"]
    meta_int = next(
        (
            d.get("meta_intensidad_garmin")
            for d in reversed(docs)
            if d.get("meta_intensidad_garmin")
        ),
        None,
    )
    meta_int = _meta_fija(
        metas["minutos_intensidad"]["semanal"], meta_int or META_INTENSIDAD_RESPALDO
    )

    dias = []
    for i in range(7):
        f = lunes + timedelta(days=i)
        doc = por_fecha.get(f.isoformat()) or {}
        act, sueno = doc.get("actividad") or {}, doc.get("sueno") or {}
        dias.append(
            {
                "fecha": f.isoformat(),
                "dia": f.strftime("%a"),
                "estado": "futuro" if f > hoy else "hoy" if f == hoy else "pasado",
                "con_datos": bool(act) and not act.get("sin_datos"),
                "pasos": act.get("pasos"),
                "kcal": act.get("kcal_totales"),
                "intensidad": act.get("minutos_intensidad"),
                "ejercicio": bool(act.get("actividades")),
                "sueno_horas": sueno.get("horas") if sueno.get("disponible") else None,
                "sueno_puntaje": sueno.get("puntaje") if sueno.get("disponible") else None,
                "meta_sueno": sueno.get("meta_horas"),
            }
        )

    con_datos = [d for d in dias if d["con_datos"]]
    pasos = [d["pasos"] for d in con_datos if d["pasos"] is not None]
    noches = [d for d in dias if d["sueno_horas"] is not None]
    puntajes = [d["sueno_puntaje"] for d in noches if d["sueno_puntaje"] is not None]
    metas_sueno = [d["meta_sueno"] for d in dias if d["meta_sueno"]]
    restantes = sum(1 for d in dias if d["estado"] != "pasado")  # hoy incluido

    def avance(total, meta, por_dia=True):
        faltan = max(meta - total, 0)
        r = {"total": total, "meta": meta, "faltan": faltan, "cumplida": total >= meta}
        if por_dia:
            r["por_dia_restante"] = round(faltan / restantes) if restantes and faltan else 0
        return r

    return {
        "desde": lunes.isoformat(),
        "hasta": (lunes + timedelta(days=6)).isoformat(),
        "en_curso": lunes <= hoy <= lunes + timedelta(days=6),
        "dias_restantes": restantes,
        "dias": dias,
        "pasos": {
            "meta_diaria": meta_pasos,
            "promedio": round(sum(pasos) / len(pasos)) if pasos else None,
            "dias_meta": sum(1 for p in pasos if p >= meta_pasos),
        },
        "kcal": avance(round(sum(d["kcal"] or 0 for d in dias)), metas["calorias"]["semanal"]),
        "ejercicio": avance(
            sum(1 for d in dias if d["ejercicio"]), metas["ejercicio"]["dias_por_semana"], False
        ),
        "intensidad": avance(sum(d["intensidad"] or 0 for d in dias), meta_int),
        "sueno": {
            "promedio_horas": round(sum(d["sueno_horas"] for d in noches) / len(noches), 2)
            if noches
            else None,
            "promedio_puntaje": round(sum(puntajes) / len(puntajes)) if puntajes else None,
            "meta_horas": metas_sueno[-1] if metas_sueno else None,
            "noches": len(noches),
        },
    }


def resumen_dia(vista: dict) -> dict:
    """Lo que la lista del historial muestra de un día (el detalle sale de /api/dia)."""
    c = vista.get("cancion") or {}
    s = vista.get("sueno") or {}
    e = vista.get("efemeride") or {}
    return _sin_vacios(
        {
            "fecha": vista["fecha"],
            "edicion": vista.get("edicion"),
            "cancion": _sin_vacios(
                {k: c.get(k) for k in ("id", "titulo", "artista", "url", "voto")}
            ),
            "sueno_horas": s.get("horas") if s.get("disponible") else None,
            "palabra": (vista.get("palabra") or {}).get("palabra"),
            "efemeride": _sin_vacios({"anio": e.get("anio"), "tema": e.get("tema")}),
            "con_audio": bool(vista.get("audios")),
        }
    )
