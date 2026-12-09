"""Voz de la locutora: elección diaria y síntesis con Google Cloud TTS (Chirp 3 HD)."""

import random
from datetime import date


def _orden(k: int, voces: list[str]) -> list[str]:
    """Orden aleatorio, pero determinista, de las voces para el bloque k de días."""
    orden = sorted(voces)
    random.Random(f"snooze-fm-voz-{k}").shuffle(orden)
    return orden


def voz_del_dia(dia: date, voces: list[str]) -> str:
    """Voz para una fecha: misma fecha → misma voz (partes A y B coinciden sin estado).

    Los días se agrupan en bloques de len(voces); en cada bloque suena cada voz
    una vez, en orden aleatorio, y nunca se repite la del día anterior.
    """
    if not voces:
        raise ValueError("No hay voces configuradas")
    n = len(voces)
    if n <= 2:  # alternar es la única forma de no repetir
        return sorted(voces)[dia.toordinal() % n]
    k, i = divmod(dia.toordinal(), n)
    orden = _orden(k, voces)
    # Con n >= 3 el ajuste solo mueve las posiciones 0 y 1, así que el último
    # del bloque anterior es siempre el de su orden sin ajustar.
    if orden[0] == _orden(k - 1, voces)[-1]:
        orden[0], orden[1] = orden[1], orden[0]
    return orden[i]


def copiloto_del_dia(dia: date) -> str:
    """El co-locutor del día (config voz.copilotos), con la misma rotación que la locutora."""
    from snooze.config import config

    return voz_del_dia(dia, config()["voz"]["copilotos"])


def sintetizar(texto: str, voz: str, destino) -> None:
    """Genera un MP3 con la voz Chirp 3 HD indicada (credenciales de Google por ADC)."""
    from google.cloud import texttospeech as tts  # import tardío: las pruebas no lo necesitan

    from snooze.config import config

    c = config()["voz"]
    respuesta = tts.TextToSpeechClient().synthesize_speech(
        input=tts.SynthesisInput(text=texto),
        voice=tts.VoiceSelectionParams(
            language_code=c["idioma"], name=f"{c['idioma']}-{c['modelo']}-{voz}"
        ),
        audio_config=tts.AudioConfig(audio_encoding=tts.AudioEncoding.MP3),
    )
    with open(destino, "wb") as f:
        f.write(respuesta.audio_content)
