"""Los flujos completos del programa, reutilizables desde los scripts (Actions) y la API.

  parte_a(hoy)   cron nocturno: datos → guion → canción → audio → ficha → memoria → manifiesto
  parte_b(hoy)   al apagar la alarma: sueño → guion → audio de la B y su cierre
  calificar()    voto 👎/👍/⭐ de la canción de un programa

Cada flujo devuelve un Resultado; quien lo llama decide qué hacer con los avisos (los
scripts terminan en rojo para que GitHub avise por correo).
"""

import os
import time
import traceback
from dataclasses import dataclass, field
from datetime import date, datetime
from functools import partial
from zoneinfo import ZoneInfo

import requests

from snooze import almacen, cancion, estilo, guion, podcast, preferencias, programa
from snooze.ajustes import metas
from snooze.colector_garmin import racha_sueno, recolectar_dias
from snooze.config import config
from snooze.datos import datos_parte_a, datos_parte_b, describir_error
from snooze.garmin import SesionGarmin
from snooze.memoria import Memoria

VOTOS = {"down": "👎", "up": "👍", "favorita": "❤️", "ninguno": "∅"}


@dataclass
class Resultado:
    hecho: bool  # False = ya estaba publicada, no se hizo nada
    resumen: str
    avisos: list[str] = field(default_factory=list)


# Orígenes que disparan la B al apagar la alarma: esperan a que Garmin sincronice el sueño.
ORIGENES_ALARMA = {"alarma", "app"}


def _inicio_disparo() -> float:
    """Cuándo empezó a sonar la A: INICIO_A (lo manda la app), si no INICIO (arranque del
    workflow), si no ahora."""
    return float(os.getenv("INICIO_A") or os.getenv("INICIO") or time.time())


def _origen() -> str:
    """Quién lanzó esta corrida (lo pone el workflow): scheduler, github-cron, alarma,
    rebuild, manual. Se guarda en la ficha y Studio lo muestra."""
    return os.getenv("SNOOZE_ORIGEN", "manual")


def _ahora() -> str:
    return datetime.now(ZoneInfo(config()["zona_horaria"])).isoformat(timespec="seconds")


def _cargar_memoria(avisos: list[str]) -> Memoria:
    memoria = Memoria.cargar()
    if memoria.version is None:
        avisos.append("memoria ilegible: no se guardó nada en ella")
    return memoria


def _con_garmin(recolectar, hoy: date, memoria: Memoria) -> dict:
    """Los datos con la sesión de Garmin; si la sesión no abre, sin ella."""
    try:
        with SesionGarmin() as g:
            return recolectar(hoy, memoria, g)
    except Exception as e:  # noqa: BLE001 — sin la sesión de Garmin el programa sale igual
        print(f"⚠ Sesión de Garmin no disponible: {describir_error(e)}")
        datos = recolectar(hoy, memoria, None)
        datos["errores"].append(f"sesion_garmin: {describir_error(e)}")
        return datos


# Si al apagar la alarma el sueño aún no está en Garmin, la B lo vuelve a pedir mientras
# suena la A (Cesar abre Garmin Connect para sincronizar) y sale cuando aparece o cuando
# ya solo queda el tiempo justo para generarla antes de que la A termine.
ESPERA_SUENO_S = 10  # cada cuánto se vuelve a pedir el sueño
RESERVA_B_S = 25  # cola del workflow + guion + voz + publicar (~15 s medidos) + margen


def _limite_espera_sueno(manifiesto: dict, inicio: float) -> float:
    """Hasta cuándo (epoch) puede esperar el sueño: fin de la A menos la reserva. `inicio`
    ≈ cuándo empezó a sonar la A (el disparo). Sin la duración de la A, la estima por la
    última sección de su línea de tiempo; sin nada, no espera (devuelve 0)."""
    duracion = manifiesto.get("duracion_a")
    if not duracion:
        linea = manifiesto.get("linea_a") or []
        duracion = linea[-1]["inicio"] + 10 if linea else 0
    return inicio + duracion - RESERVA_B_S if duracion else 0


def _esperando_sueno(recolectar, limite: float):
    """Envuelve el recolectar de la B: si el sueño no está, lo pide otra vez cada
    ESPERA_SUENO_S mientras quepa antes de `limite`. Anota cuánto esperó."""

    def con_espera(hoy: date, memoria: Memoria, g) -> dict:
        empezo = time.time()
        datos = recolectar(hoy, memoria, g)
        while (
            g is not None
            and not datos["sueno"].get("disponible")
            and time.time() + ESPERA_SUENO_S <= limite
        ):
            time.sleep(ESPERA_SUENO_S)
            datos = recolectar(hoy, memoria, g)
        datos["espera_sueno_s"] = round(time.time() - empezo)
        return datos

    return con_espera


def parte_a(
    hoy: date, forzar: bool = False, dias_anteriores: bool = True, origen: str | None = None
) -> Resultado:
    """Si la A de hoy ya está publicada, no hace nada (el cron corre dos veces).

    `dias_anteriores=False` salta la recolección de dias/ (en la mañana, para ganar tiempo)."""
    inicio = time.monotonic()
    actual = almacen.leer_json_publico(programa.MANIFIESTO)
    if actual and actual.get("fecha") == hoy.isoformat() and not forzar:
        return Resultado(False, f"La parte A del {hoy} ya está publicada; nada que hacer.")

    avisos: list[str] = []
    memoria = _cargar_memoria(avisos)
    prefs = preferencias.leer_del_dia(hoy)
    datos = _con_garmin(partial(datos_parte_a, preferencias=prefs), hoy, memoria)
    # Los locutores del día (uno o dos, según Preferences): el guion los nombra y cada
    # línea se graba con la voz de quien la dice.
    datos["locutores"] = preferencias.locutores(prefs, hoy)
    datos["estilo"] = estilo.del_dia(prefs)
    # Si la canción se eligió anoche (y quizá ya está precargada en el teléfono), es esa.
    pre = almacen.leer_json_publico(MANANA) or {}
    if pre.get("fecha") == hoy.isoformat() and pre.get("elegida"):
        datos["candidatas_cancion"] = [pre["elegida"]]
    voz, copiloto = datos["locutores"]["host"], datos["locutores"].get("cohost")

    try:
        a = guion.generar_parte_a(datos)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        print("⚠ Falló el guion con Claude: se usa la versión corta de respaldo.")
        a = guion.respaldo_parte_a(datos)
        avisos.append(f"guion de respaldo: {describir_error(e)}")

    cands = datos["candidatas_cancion"]
    elegida = next((c for c in cands if c["id"] == a["cancion_id"]), None) or cancion.respaldo(
        cands
    )

    # Orden: audio → ficha → memoria → manifiesto. El manifiesto va al final porque es lo
    # que el reintento de las 3:47 revisa para saber si la A de hoy quedó completa.
    manifiesto = programa.preparar_parte_a(
        hoy, a["guion"], elegida, voz, a.get("secciones"), copiloto
    )
    # La canción ya quedó abierta y pausada en el teléfono anoche: el atajo solo le da Play.
    # "si"/"no" (texto, como la bandera Lista del atajo): así el If del atajo lo compara fácil.
    manifiesto["precargada"] = (
        "si"
        if pre.get("fecha") == hoy.isoformat()
        and pre.get("precargada")
        and elegida
        and elegida["id"] == (pre.get("elegida") or {}).get("id")
        else "no"
    )
    programa.guardar_ficha(
        hoy,
        "parte_a",
        {
            "datos": datos,
            "guion": a,
            "cancion": elegida,
            "voz": manifiesto["voz"],
            "copiloto": copiloto,
            "efemeride": programa.efemeride_elegida(datos, a),
            "linea": manifiesto.get("linea_a"),
            "origen": origen or _origen(),
            "generada": _ahora(),
            "segundos": round(time.monotonic() - inicio),
            "avisos": avisos + datos["errores"],
        },
    )
    programa.registrar_en_memoria(memoria, hoy, a, elegida, datos.get("palabra_del_dia"))
    memoria.guardar(hoy)
    programa.publicar_manifiesto(manifiesto)

    # Ya con el programa publicado (si esto falla, la mañana no se entera): los días
    # anteriores con datos definitivos de Garmin, para el historial de la app.
    if dias_anteriores:
        try:
            with SesionGarmin() as g:
                for dia in recolectar_dias(g.api, hoy, metas()):
                    almacen.escribir_json_privado(f"dias/{dia['fecha']}.json", dia)
        except Exception as e:  # noqa: BLE001
            avisos.append(f"dias anteriores: {describir_error(e)}")

    if elegida is None:
        avisos.append("sin canción: la playlist no respondió")
    titulo = f"{elegida['titulo']} — {elegida['artista']}" if elegida else "—"
    return Resultado(
        True,
        f"✔ Parte A del {hoy} publicada · {len(a['guion'].split())} palabras · "
        f"voz {manifiesto['voz']} · canción: {titulo}",
        avisos + datos["errores"],
    )


MANANA = "manana.json"  # la canción de mañana, elegida la noche anterior (carpeta secreta)


def cancion_de_manana(manana: date, forzar: bool = False) -> Resultado:
    """A las 10 p.m.: elige la canción del programa de `manana` y la publica en
    manana.json, para que la automatización del cargador la abra y la pause (precarga).
    La parte A de la madrugada usa esta misma canción."""
    from snooze.colector_clima import recolectar_clima
    from snooze.datos import para_guion

    actual = almacen.leer_json_publico(MANANA) or {}
    if actual.get("fecha") == manana.isoformat() and not forzar:
        return Resultado(False, f"La canción del {manana} ya está elegida; nada que hacer.")
    avisos: list[str] = []
    memoria = Memoria.cargar()  # solo se lee: la canción se registra con la parte A
    prefs = preferencias.leer_del_dia(manana)
    pedido = prefs.get("cancion")
    canciones = cancion.cargar_playlist(config()["musica"]["playlist_id"])
    n = cancion.CANDIDATAS_CON_PEDIDO if pedido else cancion.CANDIDATAS
    cands = cancion.con_pedido(
        cancion.candidatas(canciones, memoria, manana, n),
        canciones,
        pedido,
        memoria,
        cancion.buscar,
    )
    try:
        clima = recolectar_clima(config(), manana)
    except Exception as e:  # noqa: BLE001
        clima = None
        avisos.append(f"clima: {describir_error(e)}")
    datos = {
        "fecha": manana.isoformat(),
        "dia_semana": manana.strftime("%A"),
        "clima": clima,
        "candidatas_cancion": cands,
        **para_guion(prefs),
    }
    por_que = ""
    try:
        r = guion.elegir_cancion(datos)
        elegida = next((c for c in cands if c["id"] == r["cancion_id"]), None)
        por_que = r.get("por_que_cancion") or ""
    except Exception as e:  # noqa: BLE001
        elegida = None
        avisos.append(f"elegir canción: {describir_error(e)}")
    elegida = elegida or cancion.respaldo(cands)
    if elegida is None:
        return Resultado(False, "La playlist no respondió: sin canción para mañana.", avisos)
    almacen.subir_json_publico(
        MANANA,
        {
            "fecha": manana.isoformat(),
            "cancion": programa.datos_cancion(elegida),
            "elegida": elegida,
            "por_que": por_que,
            "precargada": None,  # la pone la automatización del cargador (POST /api/precarga)
        },
    )
    return Resultado(
        True, f"✔ Canción del {manana}: {elegida['titulo']} — {elegida['artista']}", avisos
    )


def elegir_cancion_sin_a(hoy: date, memoria: Memoria) -> dict | None:
    """La primera candidata del día (sin Claude, para no gastar tiempo); None si falla."""
    try:
        canciones = cancion.cargar_playlist(config()["musica"]["playlist_id"])
        return cancion.respaldo(cancion.candidatas(canciones, memoria, hoy))
    except Exception as e:  # noqa: BLE001
        print(f"⚠ No se pudo elegir canción: {type(e).__name__}")
        return None


def _parte_a_de_respaldo(hoy: date, avisos: list[str]) -> tuple[dict, bytes | None]:
    """No hubo A de hoy (fallaron los disparos de la madrugada): se genera ahora, completa,
    y su audio se devuelve para ir dentro de la B. Si falla, la B sale sola como antes."""
    avisos.append("no había parte A de hoy: se generó en la mañana")
    try:
        r = parte_a(hoy, dias_anteriores=False, origen="respaldo")
        avisos.extend(r.avisos)
        ficha = almacen.leer_json_privado(f"fichas/{hoy.isoformat()}.json") or {}
        manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
        audio = requests.get(manifiesto["parte_a"], timeout=30)
        audio.raise_for_status()
        return ficha.get("parte_a") or {}, audio.content
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        avisos.append(f"parte A de respaldo: {describir_error(e)}")
        return {}, None


def parte_b(hoy: date, forzar: bool = False) -> Resultado:
    """Tiene que terminar mientras suena la A (~1.5 min). Si la B de hoy ya existe (el
    atajo se disparó dos veces), no hace nada salvo con `forzar`."""
    inicio = time.monotonic()
    manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    if manifiesto.get("parte_b_fecha") == hoy.isoformat() and not forzar:
        return Resultado(False, f"La parte B del {hoy} ya está publicada; nada que hacer.")

    ficha = almacen.leer_json_privado(f"fichas/{hoy.isoformat()}.json") or {}
    a = ficha.get("parte_a") or {}
    avisos: list[str] = []
    audio_a = None
    if not a:
        a, audio_a = _parte_a_de_respaldo(hoy, avisos)
    elegida = a.get("cancion")
    prefs = preferencias.leer_del_dia(hoy)
    if a.get("voz"):  # los de la A de hoy (la ficha dice si fue a una o dos voces)
        locutores = {"host": a["voz"]} | ({"cohost": a["copiloto"]} if a.get("copiloto") else {})
    else:
        locutores = preferencias.locutores(prefs, hoy)
    # El estilo de la A de hoy, para que las dos partes suenen igual.
    estilo_b = ((a.get("datos") or {}).get("estilo")) or estilo.del_dia(prefs)
    secciones_a = (a.get("guion") or {}).get("secciones") or []
    texto_a = (
        guion.transcripcion([ln for s in secciones_a for ln in guion.lineas_de(s)], locutores)
        if secciones_a
        else (a.get("guion") or {}).get("guion", "")
    )

    memoria = _cargar_memoria(avisos)
    elegida_por_b = None
    if elegida is None:  # no hay A de hoy: la B elige la canción para no repetir la de ayer
        elegida_por_b = elegida = elegir_cancion_sin_a(hoy, memoria)
        print(f"⚠ Sin parte A de hoy; canción elegida por la B: {elegida and elegida['titulo']}")

    # Solo cuando la alarma la disparó y la A de hoy ya está sonando (no en Rebuild ni
    # cuando la B trae la A de respaldo).
    limite = 0.0
    if audio_a is None and not forzar and _origen() in ORIGENES_ALARMA:
        limite = _limite_espera_sueno(manifiesto, _inicio_disparo())
    datos = _con_garmin(_esperando_sueno(datos_parte_b, limite), hoy, memoria)
    espera_sueno_s = datos.pop("espera_sueno_s", 0)  # para la ficha, no para el guion
    if espera_sueno_s >= ESPERA_SUENO_S:
        print(f"Esperé el sueño {espera_sueno_s} s")
    datos["locutores"] = locutores
    datos["estilo"] = estilo_b
    previa = ((a.get("datos") or {}).get("garmin") or {}).get("racha_sueno_previa")
    datos["racha_sueno"] = racha_sueno(previa, datos["sueno"])
    print(
        f"Datos listos en {time.monotonic() - inicio:.0f} s · "
        f"sueño disponible: {datos['sueno'].get('disponible')}"
    )

    try:
        b = guion.generar_parte_b(datos, texto_a, elegida)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        print("⚠ Falló el guion con Claude: se usa la versión corta de respaldo.")
        b = guion.respaldo_parte_b(datos, elegida)
        avisos.append(f"guion de respaldo: {describir_error(e)}")
    print(f"Guion listo en {time.monotonic() - inicio:.0f} s")

    publicado = programa.publicar_parte_b(
        hoy,
        b["guion"],
        elegida,
        b.get("cierre"),
        antes=audio_a,
        linea_antes=a.get("linea"),
        lineas=b.get("lineas"),
        cierre_quien=b.get("cierre_quien"),
        locutores=locutores,
        inicio_musica=b.get("inicio_musica"),
    )
    programa.guardar_ficha(
        hoy,
        "parte_b",
        {
            "datos": datos,
            "guion": b,
            "linea": publicado.get("linea_b"),
            "linea_salida": publicado.get("linea_salida"),
            "origen": _origen(),
            "generada": _ahora(),
            "segundos": round(time.monotonic() - inicio),
            "espera_sueno_s": espera_sueno_s,
            "avisos": avisos + datos["errores"],
        },
    )
    programa.registrar_en_memoria(memoria, hoy, b, elegida_por_b)
    memoria.guardar(hoy)

    # Ya con todo publicado: el episodio del podcast privado y su feed.
    try:
        podcast.publicar_dia(hoy)
    except Exception as e:  # noqa: BLE001 — el programa ya salió; el podcast espera
        avisos.append(f"podcast: {describir_error(e)}")

    return Resultado(
        True,
        f"✔ Parte B del {hoy} publicada en {time.monotonic() - inicio:.0f} s · "
        f"{len(b['guion'].split())} palabras",
        avisos + datos["errores"],
    )


def cancion_del_dia(dia: date) -> dict | None:
    """La canción del programa de ese día: la de la ficha, o la del manifiesto si la
    eligió la B (no hubo A)."""
    ficha = almacen.leer_json_privado(f"fichas/{dia.isoformat()}.json") or {}
    elegida = (ficha.get("parte_a") or {}).get("cancion")
    if elegida:
        return elegida
    manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    c = manifiesto.get("cancion")
    if manifiesto.get("parte_b_fecha") == dia.isoformat() and c:
        return {"id": c["url"].split("v=")[-1], "titulo": c["titulo"], "artista": c["artista"]}
    return None


def calificar(voto: str, dia: date) -> dict:
    """Registra el voto de la canción del programa de `dia`. Devuelve la canción.

    down 👎 sale de la rotación · ninguno: rotación normal (quitar el voto)
    up 👍 se recomienda 1.5 veces más · favorita ❤️ el doble (ver cancion.PESOS).
    Manda el último voto emitido (`votado`), así se puede cambiar de opinión.
    """
    if voto not in VOTOS:
        raise ValueError(f"Voto inválido: {voto}")
    c = cancion_del_dia(dia)
    if c is None:
        raise LookupError(f"No hay canción registrada para el {dia}.")
    memoria = Memoria.cargar()
    if memoria.version is None:
        raise RuntimeError("La memoria no se pudo leer; el voto no se guardó")
    votado = datetime.now(ZoneInfo(config()["zona_horaria"])).isoformat(timespec="seconds")
    memoria.registrar(
        "calificaciones",
        dia,
        {
            "id": c["id"],
            "titulo": c["titulo"],
            "artista": c["artista"],
            "voto": voto,
            "votado": votado,
        },
    )
    memoria.guardar(dia)
    return c
