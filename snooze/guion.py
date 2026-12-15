"""Guion de la locutora con la API de Claude.

Las instrucciones viven en prompts/locutora.md (en inglés, editables sin tocar código).
Cada parte devuelve JSON con esquema fijo (salidas estructuradas): el texto a leer y lo que
se usó (canción, chiste, efeméride, dato curioso) para registrarlo en la memoria.

Credenciales: en local, el perfil de `ant auth login`; en Actions, ANTHROPIC_API_KEY.
"""

import json
from datetime import date
from functools import cache

import anthropic

from snooze.config import RAIZ, config

# Si un clasificador de seguridad rechaza la petición (stop_reason "refusal"), la API la
# reintenta sola en otro modelo según la categoría: el programa no se queda sin guion.
BETAS_RESPALDO = ["server-side-fallback-2026-07-01"]


@cache
def instrucciones() -> str:
    return (RAIZ / "prompts" / "locutora.md").read_text(encoding="utf-8")


@cache
def _cliente() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def _esquema(propiedades: dict) -> dict:
    return {
        "type": "json_schema",
        "schema": {
            "type": "object",
            "properties": propiedades,
            "required": list(propiedades),
            "additionalProperties": False,
        },
    }


# Temas de las secciones de la parte A, en el orden en que suenan. Cada sección se sintetiza
# aparte para saber en qué segundo empieza: la app muestra la tarjeta de ese tema.
TEMAS_A = ["saludo", "clima", "agenda", "metas", "palabra", "cierre"]


# Dos locutores: "host" (la locutora del día) y "cohost" (el co-locutor). Cada línea se
# graba con la voz de quien la dice.
QUIENES = ["host", "cohost"]


def lineas_de(seccion: dict) -> list[dict]:
    """Las líneas de una sección; las de antes (o del respaldo) son un solo texto del host."""
    if seccion.get("lineas"):
        return [ln for ln in seccion["lineas"] if ln.get("texto", "").strip()]
    texto = (seccion.get("texto") or "").strip()
    return [{"quien": "host", "texto": texto}] if texto else []


def unir_secciones(secciones: list[dict]) -> str:
    return " ".join(ln["texto"].strip() for s in secciones for ln in lineas_de(s))


def transcripcion(lineas: list[dict], nombres: dict) -> str:
    """El diálogo con el nombre de quien habla en cada línea (para que la B lo lea)."""
    return "\n".join(f"{nombres.get(ln['quien'], ln['quien'])}: {ln['texto']}" for ln in lineas)


def esquema_parte_a(ids_canciones: list[str]) -> dict:
    cancion = {"type": "string", "description": "id of the chosen song candidate"}
    if ids_canciones:
        cancion["enum"] = ids_canciones
    return _esquema(
        {
            "secciones": {
                "type": "array",
                "description": "Part A exactly as it will be read aloud, split by topic in the order it is read",
                "items": {
                    "type": "object",
                    "properties": {
                        "tema": {"type": "string", "enum": TEMAS_A},
                        "lineas": {
                            "type": "array",
                            "description": "the dialogue of this topic, line by line, in order",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "quien": {"type": "string", "enum": QUIENES},
                                    "texto": {"type": "string"},
                                },
                                "required": ["quien", "texto"],
                                "additionalProperties": False,
                            },
                        },
                    },
                    "required": ["tema", "lineas"],
                    "additionalProperties": False,
                },
            },
            "cancion_id": cancion,
            "efemeride": {
                "type": "string",
                "description": "for the app, not read aloud: the On this day event you picked (its text)",
            },
            "efemeride_anio": {
                "type": "integer",
                "description": "for the app: the year (anio) of the On this day event you picked, or 0 if none",
            },
            "por_que_cancion": {
                "type": "string",
                "description": "for the app, not read aloud: one short sentence on why this song fits today",
            },
            "chistes": {
                "type": "array",
                "items": {"type": "string"},
                "description": "each joke or pun you used, in a few words",
            },
            "dato_curioso": {
                "type": "string",
                "description": "a fact you stated about the song or the artist, or empty string (On this day does not count)",
            },
        }
    )


ESQUEMA_PARTE_B = _esquema(
    {
        "lineas": {
            "type": "array",
            "description": "Part B up to (not including) the song introduction, as a dialogue, line by line",
            "items": {
                "type": "object",
                "properties": {
                    "quien": {"type": "string", "enum": QUIENES},
                    "texto": {"type": "string"},
                },
                "required": ["quien", "texto"],
                "additionalProperties": False,
            },
        },
        "inicio_musica": {
            "type": "integer",
            "description": "index in lineas of the first line that plays with the song already under it (about halfway through the sleep report)",
        },
        "cierre": {
            "type": "object",
            "description": "the song introduction: one or two sentences by ONE host that end Part B; they play over the start of the song",
            "properties": {
                "quien": {"type": "string", "enum": QUIENES},
                "texto": {"type": "string"},
            },
            "required": ["quien", "texto"],
            "additionalProperties": False,
        },
        "conclusion_sueno": {
            "type": "string",
            "description": "for the app, not read aloud: one-line takeaway about last night's sleep (or that it has not synced)",
        },
        "consejo": {
            "type": "string",
            "description": "for the app, not read aloud: one practical tip for tonight, based on the sleep data (empty string if there is no data)",
        },
        "chistes": {
            "type": "array",
            "items": {"type": "string"},
            "description": "each joke or pun you used, in a few words",
        },
        "dato_curioso": {
            "type": "string",
            "description": "a fact you stated about the song or the artist, or empty string (On this day does not count)",
        },
    }
)


def _pedir(mensaje: str, formato: dict, system: str | None = None) -> dict:
    ajustes = config()["guion"]
    respuesta = _cliente().beta.messages.create(
        model=ajustes["modelo"],
        max_tokens=16000,
        betas=BETAS_RESPALDO,
        fallbacks="default",
        system=system or instrucciones(),
        output_config={"effort": ajustes["esfuerzo"], "format": formato},
        messages=[{"role": "user", "content": mensaje}],
    )
    if respuesta.stop_reason == "refusal":
        raise RuntimeError(f"El guion fue rechazado: {respuesta.stop_details}")
    if respuesta.stop_reason == "max_tokens":
        raise RuntimeError("El guion se cortó por max_tokens")
    texto = next(b.text for b in respuesta.content if b.type == "text")
    resultado = json.loads(texto)
    resultado["_uso"] = {
        "modelo": respuesta.model,
        "entrada": respuesta.usage.input_tokens,
        "salida": respuesta.usage.output_tokens,
    }
    return resultado


def _json(datos) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=1)


ELEGIR_CANCION = """You pick tomorrow morning's wake-up song for Cesar's one-listener radio show, Snooze FM, from a list of candidates. Pick the one that best fits tomorrow: the weather, the weekday, his mood and goals. Candidates with "favorita": true are favorites and "me_gusta": true are liked songs: prefer them now and then, not every day. If "pedido_cancion" is set, it is his request (an artist, a song or a mood): candidates with "pedida": true matched it, so pick one of them if it really is what he asked for (those with "fuera_de_playlist": true came from a search: check that the title or artist truly matches). Also write "por_que_cancion" in English: one short sentence for the app on why this song fits tomorrow, based only on the data."""


def elegir_cancion(datos: dict) -> dict:
    """La canción de mañana, elegida la noche anterior (para precargarla al conectar el
    cargador). Una llamada corta: solo el id y el porqué."""
    ids = [c["id"] for c in datos.get("candidatas_cancion") or []]
    cancion = {"type": "string", "description": "id of the chosen song candidate"}
    if ids:
        cancion["enum"] = ids
    formato = _esquema(
        {
            "cancion_id": cancion,
            "por_que_cancion": {
                "type": "string",
                "description": "for the app: one short sentence on why this song fits tomorrow",
            },
        }
    )
    return _pedir(
        "Pick tomorrow's song from this data:\n\n" + _json(datos), formato, ELEGIR_CANCION
    )


def generar_parte_a(datos: dict) -> dict:
    ids = [c["id"] for c in datos.get("candidatas_cancion") or []]
    a = _pedir(
        "Write Part A of today's show from this data:\n\n" + _json(datos), esquema_parte_a(ids)
    )
    a["secciones"] = [s for s in a["secciones"] if lineas_de(s)]
    a["guion"] = unir_secciones(a["secciones"])
    return a


def generar_parte_b(datos: dict, parte_a: str, cancion: dict | None) -> dict:
    mensaje = (
        "Write Part B of today's show.\n\n"
        f"Part A, as it was aired:\n<part_a>\n{parte_a}\n</part_a>\n\n"
        f"Today's song:\n{_json(cancion)}\n\n"
        f"Data:\n{_json(datos)}"
    )
    b = _pedir(mensaje, ESQUEMA_PARTE_B)
    b["lineas"] = [ln for ln in b["lineas"] if ln.get("texto", "").strip()]
    cierre = b["cierre"]
    b["cierre"], b["cierre_quien"] = cierre["texto"].strip(), cierre["quien"]
    b["cuerpo"] = " ".join(ln["texto"].strip() for ln in b["lineas"])
    b["guion"] = f"{b['cuerpo']} {b['cierre']}".strip()
    return b


def respaldo_parte_a(datos: dict) -> dict:
    """Parte A mínima sin Claude (si la API falla): saludo, clima y paso a la parte B."""
    dia = date.fromisoformat(datos["fecha"])
    secciones = [
        {
            "tema": "saludo",
            "texto": f"Good morning, Cesar! It's {dia.strftime('%A, %B')} {dia.day}, and this is "
            "Snooze FM. Our script writer overslept today, so this is the short version.",
        }
    ]
    clima = datos.get("clima")
    if clima:
        secciones.append(
            {
                "tema": "clima",
                "texto": f"In Guatemala City, expect {clima['temp_min']} to {clima['temp_max']} degrees"
                + (
                    ", with a chance of rain, so bring an umbrella."
                    if clima["horas_con_lluvia_probable"]
                    else ", and it looks dry."
                ),
            }
        )
    palabra = datos.get("palabra_del_dia")
    if palabra and palabra.get("definicion"):
        secciones.append(
            {
                "tema": "palabra",
                "texto": f"Your word of the day is {palabra['palabra']}. "
                f"It means: {palabra['definicion']}.",
            }
        )
    secciones.append({"tema": "cierre", "texto": "Now, let's see how you slept."})
    cands = datos.get("candidatas_cancion") or []
    return {
        "guion": unir_secciones(secciones),
        "secciones": secciones,
        "cancion_id": cands[0]["id"] if cands else "",
        "efemeride": "",
        "efemeride_anio": 0,
        "por_que_cancion": "",
        "chistes": [],
        "dato_curioso": "",
        "_uso": {"respaldo": True},
    }


def respaldo_parte_b(datos: dict, cancion: dict | None) -> dict:
    """Parte B mínima sin Claude: sueño en una frase y presentación simple de la canción."""
    s = datos.get("sueno") or {}
    if s.get("disponible"):
        frases = [
            f"Cesar, you slept about {round(s['horas'], 1)} hours, and your goal is {s['meta_horas']}."
        ]
        if s.get("puntaje") is not None:
            frases.append(f"Your sleep score is {s['puntaje']}.")
    else:
        frases = [
            "Your watch hasn't synced last night's sleep yet. Open Garmin Connect when you get a chance."
        ]
    frases.append("Have a great day.")
    cierre = f"Here's {cancion['titulo']}, by {cancion['artista']}." if cancion else ""
    return {
        "guion": " ".join([*frases, cierre]).strip(),
        "cierre": cierre,
        "conclusion_sueno": frases[0],
        "consejo": "",
        "chistes": [],
        "dato_curioso": "",
        "_uso": {"respaldo": True},
    }
