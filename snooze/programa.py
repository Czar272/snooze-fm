"""Ensamblado del programa: voz, audios, manifiesto para el atajo, ficha del día y memoria.

Archivos en el bucket público (carpeta secreta, sin caché), con nombre fijo para el atajo:
  parte_a.mp3, parte_b.mp3, salida.mp3 (cierre de la B, suena encima de la canción)
  hoy.json  → manifiesto: fecha, URLs de los audios, canción; `parte_b` vacío hasta que
              la Action de la mañana la genere (el atajo espera a que tenga la fecha de hoy).
Copias con fecha (AAAA-MM-DD/...) para el historial; el bucket las borra a los 90 días.
En el bucket privado: fichas/AAAA-MM-DD.json con datos, guion y lo usado (para la app futura).
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from snooze import almacen, cancion
from snooze.config import RAIZ, config
from snooze.voz import sintetizar, voz_del_dia

MANIFIESTO = "hoy.json"


def hoy_local() -> date:
    """La fecha en Guatemala (las Actions corren en UTC)."""
    return datetime.now(ZoneInfo(config()["zona_horaria"])).date()


def dividir_salida(texto: str, frases_salida: int = 2) -> tuple[str, str]:
    """Separa el cierre (últimas frases) que suena encima de la canción."""
    frases = re.split(r"(?<=[.!?])\s+", texto.strip())
    n = min(frases_salida, max(len(frases) - 1, 0))
    if n == 0:
        return texto.strip(), ""
    return " ".join(frases[:-n]), " ".join(frases[-n:])


def separar_cierre(guion_b: str, cierre: str | None) -> tuple[str, str]:
    """(principal, cierre): el cierre que mandó Claude si el guion termina con él; si no,
    las dos últimas frases (regla de puntuación, falla con títulos como "Mr. Blue Sky")."""
    guion_b, cierre = guion_b.strip(), (cierre or "").strip()
    if cierre and guion_b.endswith(cierre) and len(cierre) < len(guion_b):
        return guion_b[: -len(cierre)].strip(), cierre
    return dividir_salida(guion_b)


def sintetizar_con_respaldo(texto: str, dia: date, destino: Path, voz: str | None = None) -> str:
    """Sintetiza con `voz` (o la del día); si falla, con la de respaldo. Devuelve la voz usada."""
    c = config()["voz"]
    voz = voz or voz_del_dia(dia, c["opciones"])
    try:
        sintetizar(texto, voz, destino)
        return voz
    except Exception:  # noqa: BLE001 — voz no disponible, cuota, etc.
        if voz == c["respaldo"]:
            raise
        sintetizar(texto, c["respaldo"], destino)
        return c["respaldo"]


def _subir(origen: Path, nombre: str, dia: date) -> str:
    almacen.subir_audio(origen, f"{dia.isoformat()}/{nombre}")  # copia para el historial
    return almacen.subir_audio(origen, nombre)


def datos_cancion(elegida: dict | None) -> dict | None:
    """Lo que el atajo necesita de la canción: título, artista y enlace."""
    if elegida is None:
        return None
    apple_id = elegida.get("apple_id") or cancion.apple_id(elegida["titulo"], elegida["artista"])
    return {
        "titulo": elegida["titulo"],
        "artista": elegida["artista"],
        "url": cancion.url(elegida["id"]),
        "duracion_s": elegida.get("duracion_s"),  # para avisar al terminar la canción
        "apple_id": apple_id,  # para que la app nativa la reproduzca desde Apple Music
    }


def duracion_mp3(ruta: Path) -> float:
    from mutagen.mp3 import MP3

    return MP3(ruta).info.length


# Volumen parejo: cada línea se normaliza a la misma sonoridad (LUFS), así ninguna voz
# suena más bajo que la otra; las que van encima de la canción, un poco más fuerte.
LUFS_VOZ = -16
LUFS_ENCIMA_DE_MUSICA = -13


def normalizar_volumen(ruta: Path, lufs: float = LUFS_VOZ) -> None:
    """Lleva el audio a `lufs` con ffmpeg (loudnorm). Sin ffmpeg (pruebas locales), nada."""
    if not shutil.which("ffmpeg"):
        return
    tmp = ruta.with_name(ruta.stem + "_norm.mp3")
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", str(ruta)]
        + ["-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11", "-ar", "24000", "-ac", "1", "-b:a", "64k"]
        + [str(tmp)],
        check=True,
    )
    tmp.replace(ruta)


def sintetizar_lineas(
    lineas: list[dict],
    voces: dict,
    dia: date,
    carpeta: Path,
    prefijo: str = "linea",
    lufs: float = LUFS_VOZ,
) -> list[Path]:
    """Cada línea del diálogo en su propio audio, con la voz de quien la dice (`voces`:
    host/cohost → voz) y el volumen normalizado. En paralelo: la B tiene que salir rápido."""

    def una(i_ln):
        i, ln = i_ln
        ruta = carpeta / f"{prefijo}_{i:03d}.mp3"
        sintetizar_con_respaldo(ln["texto"], dia, ruta, voces.get(ln.get("quien")) or voces["host"])
        normalizar_volumen(ruta, lufs)
        return ruta

    with ThreadPoolExecutor(max_workers=6) as hilos:
        return list(hilos.map(una, enumerate(lineas)))


def sintetizar_por_secciones(
    secciones: list[dict],
    dia: date,
    carpeta: Path,
    destino: Path,
    voz: str | None = None,
    copiloto: str | None = None,
) -> tuple[str, list[dict]]:
    """Cada línea de cada sección en su propio audio (con la voz de quien habla) y luego
    todas unidas en `destino`. Devuelve la voz del host y la línea de tiempo:
    [{"tema", "inicio"}] (segundos desde el inicio del audio), para que la app muestre la
    tarjeta de lo que están contando."""
    from snooze.guion import lineas_de

    voz = voz or voz_del_dia(dia, config()["voz"]["opciones"])
    voces = {"host": voz, "cohost": copiloto or voz}
    todas, inicios = [], []
    for s in secciones:
        inicios.append((s["tema"], len(todas)))
        todas.extend(lineas_de(s))
    partes = sintetizar_lineas(todas, voces, dia, carpeta)
    duraciones = [duracion_mp3(p) for p in partes]
    linea = [{"tema": t, "inicio": round(sum(duraciones[:i]), 2)} for t, i in inicios]
    unir_mp3(*partes, destino=destino)
    return voz, linea


def preparar_parte_a(
    dia: date,
    guion_a: str,
    elegida: dict | None,
    voz: str | None = None,
    secciones: list[dict] | None = None,
    copiloto: str | None = None,
) -> dict:
    """Sintetiza y sube el audio de la A; devuelve el manifiesto SIN publicarlo.

    El manifiesto se publica al final (publicar_manifiesto), después de la ficha y la
    memoria: si algo falla antes, hoy.json sigue con la fecha vieja y el reintento de
    las 3:47 vuelve a generar todo. `voz`: la de las preferencias; None = la del día.
    Con `secciones`, el manifiesto lleva la línea de tiempo (`linea_a`).
    """
    linea = None
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / "parte_a.mp3"
        if secciones:
            voz, linea = sintetizar_por_secciones(secciones, dia, Path(tmp), mp3, voz, copiloto)
        else:
            voz = sintetizar_con_respaldo(guion_a, dia, mp3, voz)
        url_a = _subir(mp3, "parte_a.mp3", dia)
        duracion_a = round(duracion_mp3(mp3), 1)  # la B espera el sueño mientras suena
    manifiesto = {
        "fecha": dia.isoformat(),
        "voz": voz,
        "copiloto": copiloto,
        "parte_a": url_a,
        "parte_b": None,
        "salida": None,
        "parte_b_fecha": None,
        "cancion": datos_cancion(elegida),
        "linea_a": linea,
        "duracion_a": duracion_a,
    }
    return manifiesto


def publicar_manifiesto(manifiesto: dict) -> None:
    almacen.subir_json_publico(MANIFIESTO, manifiesto)


def manifiesto_para_b(actual: dict | None, dia: date, cancion_b: dict | None) -> dict:
    """El manifiesto sobre el que se publica la B.

    Si la A de hoy está publicada, se respeta tal cual (su canción y su voz). Si no
    (fallaron los dos intentos de la madrugada), `fecha` se deja como estaba para que
    el atajo no reproduzca una A vieja, la voz se libera y la canción pasa a ser la que
    eligió la B: nunca suena la canción de ayer.
    """
    m = dict(actual or {})
    if m.get("fecha") == dia.isoformat():
        return m
    m.setdefault("fecha", None)
    m["voz"] = None
    m["copiloto"] = None
    if cancion_b is not None:
        m["cancion"] = datos_cancion(cancion_b)
    return m


def unir_mp3(*partes: Path, destino: Path) -> None:
    """Un audio detrás del otro (mismo formato de TTS): ffmpeg sin recodificar si está;
    si no, los cuadros MP3 seguidos, que los reproductores leen igual."""
    if len(partes) == 1:
        shutil.copyfile(partes[0], destino)
    elif shutil.which("ffmpeg"):
        lista = destino.with_suffix(".txt")
        lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in partes))
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista)]
            + ["-c", "copy", str(destino)],
            check=True,
        )
    else:
        destino.write_bytes(b"".join(p.read_bytes() for p in partes))


def publicar_parte_b(
    dia: date,
    guion_b: str,
    cancion_b: dict | None = None,
    cierre: str | None = None,
    antes: bytes | None = None,
    linea_antes: list[dict] | None = None,
    lineas: list[dict] | None = None,
    cierre_quien: str | None = None,
    locutores: dict | None = None,
    inicio_musica: int | None = None,
) -> dict:
    """Sube la B y su cierre y marca el manifiesto como listo para hoy.

    `antes` = el audio de una A generada en la mañana (respaldo): va dentro de la B,
    porque el atajo ya pasó el momento de reproducir la A (`linea_antes`, su línea de
    tiempo). El manifiesto lleva la línea de la B (`linea_b`): el sueño, y antes la A.
    Con `lineas` (diálogo), cada una con la voz de quien la dice; el cierre, con la de
    `cierre_quien`. `inicio_musica` = la línea desde la que entra la canción: de ahí en
    adelante (más el cierre) todo va en la salida, que suena encima de la música."""
    principal, salida = separar_cierre(guion_b, cierre)
    manifiesto = manifiesto_para_b(almacen.leer_json_publico(MANIFIESTO), dia, cancion_b)
    voz = manifiesto.get("voz")  # la misma de la A, aunque la A haya usado la de respaldo
    locutores = locutores or {}
    copiloto = locutores.get("cohost") if locutores else manifiesto.get("copiloto")
    manifiesto["linea_salida"] = None  # nunca la de otro día
    with tempfile.TemporaryDirectory() as tmp:
        mp3_b, mp3_s = Path(tmp) / "parte_b.mp3", Path(tmp) / "salida.mp3"
        if lineas:
            voz = locutores.get("host") or voz or voz_del_dia(dia, config()["voz"]["opciones"])
            voces = {"host": voz, "cohost": copiloto or voz}  # a una voz, todo lo dice el host
            corte = (
                inicio_musica if inicio_musica and 0 < inicio_musica < len(lineas) else len(lineas)
            )
            previas, encima = lineas[:corte], lineas[corte:]
            if cierre:
                encima = [*encima, {"quien": cierre_quien or "host", "texto": cierre}]
            unir_mp3(*sintetizar_lineas(previas, voces, dia, Path(tmp), "b"), destino=mp3_b)
            salida, voz_salida = "", None
            if encima:
                partes_s = sintetizar_lineas(
                    encima, voces, dia, Path(tmp), "s", LUFS_ENCIMA_DE_MUSICA
                )
                unir_mp3(*partes_s, destino=mp3_s)
                inicio_cierre = sum(duracion_mp3(p) for p in partes_s[:-1]) if cierre else 0
                manifiesto["linea_salida"] = (
                    [{"tema": "sueno", "inicio": 0.0}] if len(encima) > 1 else []
                ) + [{"tema": "cancion", "inicio": round(inicio_cierre, 2)}]
        else:
            voz = sintetizar_con_respaldo(principal, dia, mp3_b, voz)
            voz_salida = voz
        linea = [{"tema": "sueno", "inicio": 0.0}]
        if antes:
            mp3_a, mp3_ab = Path(tmp) / "a.mp3", Path(tmp) / "ab.mp3"
            mp3_a.write_bytes(antes)
            unir_mp3(mp3_a, mp3_b, destino=mp3_ab)
            mp3_b = mp3_ab
            try:
                inicio_b = round(duracion_mp3(mp3_a), 2)
            except Exception:  # noqa: BLE001 — sin duración, la B no lleva línea
                inicio_b = None
            linea = (
                (linea_antes or [{"tema": "saludo", "inicio": 0.0}])
                + [{"tema": "sueno", "inicio": inicio_b}]
                if inicio_b is not None
                else None
            )
        manifiesto["linea_b"] = linea
        manifiesto["parte_b"] = _subir(mp3_b, "parte_b.mp3", dia)
        manifiesto["salida"] = None  # nunca dejar el cierre de otro día
        if lineas and mp3_s.exists():
            manifiesto["salida"] = _subir(mp3_s, "salida.mp3", dia)
        elif salida:
            sintetizar_con_respaldo(salida, dia, mp3_s, voz_salida)
            manifiesto["salida"] = _subir(mp3_s, "salida.mp3", dia)
        manifiesto["voz"] = manifiesto.get("voz") or voz
        manifiesto["copiloto"] = manifiesto.get("copiloto") or (copiloto if lineas else None)
    manifiesto["parte_b_fecha"] = dia.isoformat()
    almacen.subir_json_publico(MANIFIESTO, manifiesto)
    return manifiesto


def terminar(avisos: list[str]) -> None:
    """Al final de una parte ya publicada: si algo salió degradado, la Action termina en
    rojo para que GitHub avise por correo (el programa igual salió al aire)."""
    if avisos:
        print("✘ Salió con avisos:\n  - " + "\n  - ".join(avisos))
        sys.exit(1)


def version() -> dict:
    """Con qué se generó: commit, modelo y huella del prompt (para comparar fichas)."""
    commit = os.getenv("GITHUB_SHA", "")[:7]
    if not commit:
        try:
            commit = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=RAIZ,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
        except Exception:  # noqa: BLE001
            commit = "local"
    prompt = (RAIZ / "prompts" / "locutora.md").read_bytes()
    return {
        "commit": commit,
        "modelo": config()["guion"]["modelo"],
        "prompt": hashlib.sha256(prompt).hexdigest()[:8],
    }


def efemeride_elegida(datos: dict, guion_a: dict) -> dict | None:
    """La efeméride que contó la locutora, con su enlace a Wikipedia (por el año)."""
    anio = guion_a.get("efemeride_anio")
    for e in datos.get("on_this_day") or []:
        if anio and e.get("anio") == anio:
            return {k: e.get(k) for k in ("anio", "texto", "tema", "enlace")}
    return None


def guardar_ficha(dia: date, seccion: str, contenido: dict) -> None:
    """Agrega una sección (parte_a / parte_b) a la ficha del día en el bucket privado."""
    ruta = f"fichas/{dia.isoformat()}.json"
    ficha = almacen.leer_json_privado(ruta) or {"fecha": dia.isoformat()}
    ficha[seccion] = {**contenido, "version": version()}
    almacen.escribir_json_privado(ruta, ficha)


def registrar_en_memoria(
    memoria, dia: date, guion: dict, elegida: dict | None = None, palabra: dict | None = None
) -> None:
    for chiste in guion.get("chistes") or []:
        memoria.registrar("chistes", dia, {"texto": chiste})
    if guion.get("dato_curioso"):
        memoria.registrar("datos_curiosos", dia, {"texto": guion["dato_curioso"]})
    if guion.get("efemeride"):
        memoria.registrar("efemerides", dia, {"texto": guion["efemeride"]})
    if elegida:
        cancion.registrar(memoria, dia, elegida)
    if palabra:
        memoria.registrar("palabras", dia, {"id": palabra["palabra"], "texto": palabra["palabra"]})
