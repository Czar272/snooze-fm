"""Lo que la app muestra de cada día, armado a partir de la ficha, el manifiesto y los votos.

Funciones puras (sin nube) para poder probarlas; la API les pasa lo que lee del bucket.
"""

AUDIOS = ("parte_a", "parte_b", "salida")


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
            "audios": audios,
            "cancion": cancion,
            "guion": _sin_vacios(
                {"parte_a": guion_a.get("guion"), "parte_b": guion_b.get("guion")}
            ),
            "sueno": datos_b.get("sueno"),
            "conclusion_sueno": guion_b.get("conclusion_sueno"),
            "consejo": guion_b.get("consejo"),
            "garmin": datos_a.get("garmin"),
            "clima": datos_a.get("clima"),
            "calendario": datos_a.get("calendario"),
            "palabra": datos_a.get("palabra_del_dia"),
            "efemeride": a.get("efemeride"),
            "dato_curioso": guion_a.get("dato_curioso") or guion_b.get("dato_curioso"),
            "errores": (datos_a.get("errores") or []) + (datos_b.get("errores") or []),
        }
    )
