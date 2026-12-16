"""API del centro de control (Cloud Run). Sirve la app web en / y los datos en /api.

Protegida con un token personal (`Authorization: Bearer <token>`); el token vive en
Secret Manager y Cloud Run lo entrega como la variable API_TOKEN.

Local:  API_TOKEN=prueba uv run --extra api uvicorn snooze.api:app --reload
"""

import hmac
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from snooze import (
    acciones,
    ajustes,
    almacen,
    estilo,
    estudio,
    flujos,
    notificaciones,
    podcast,
    preferencias,
    programa,
)
from snooze.colector_garmin import lunes_de
from snooze.config import RAIZ
from snooze.memoria import Memoria
from snooze.vistas import resumen_dia, vista_dia, vista_semana

MAX_DIAS = 120
HISTORIAL_DIAS = 90  # lo que guarda el bucket de audio

app = FastAPI(title="Snooze FM", docs_url=None, redoc_url=None, openapi_url=None)
_bearer = HTTPBearer(auto_error=False)


def autorizado(
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> None:
    esperado = os.getenv("API_TOKEN", "")
    if not esperado or cred is None or not hmac.compare_digest(cred.credentials, esperado):
        raise HTTPException(401, "Token inválido", headers={"WWW-Authenticate": "Bearer"})


def _token_de_google(token: str) -> str | None:
    """El correo de la cuenta de servicio si `token` es un ID token de Google válido para
    este servicio (lo manda Cloud Scheduler); None si no."""
    audiencia = os.getenv("SERVICIO_URL", "")
    if not audiencia or token.count(".") != 2:
        return None
    try:
        from google.auth.transport.requests import Request
        from google.oauth2 import id_token

        datos = id_token.verify_oauth2_token(token, Request(), audience=audiencia)
    except Exception:  # noqa: BLE001
        return None
    return datos.get("email") if datos.get("email_verified") else None


def autorizado_o_scheduler(
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> None:
    """El token personal, o un ID token de Google de la cuenta de Cloud Scheduler."""
    esperado = os.getenv("API_TOKEN", "")
    if cred and esperado and hmac.compare_digest(cred.credentials, esperado):
        return
    cuenta = os.getenv("SCHEDULER_SA", "")
    if cred and cuenta and _token_de_google(cred.credentials) == cuenta:
        return
    raise HTTPException(401, "Token inválido", headers={"WWW-Authenticate": "Bearer"})


def _lanzar(accion: str) -> dict:
    try:
        acciones.lanzar(accion)
    except acciones.SinToken:
        raise HTTPException(503, "Falta configurar el token de GitHub") from None
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"No se pudo lanzar: {type(e).__name__}") from None
    return {"lanzada": accion}


def _fecha(texto: str) -> date:
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise HTTPException(400, "Fecha inválida (AAAA-MM-DD)") from None


def _vista(dia: date, ficha=None, manifiesto=None, votos=None) -> dict | None:
    f = dia.isoformat()
    return vista_dia(
        f,
        ficha if ficha is not None else almacen.leer_json_privado(f"fichas/{f}.json"),
        manifiesto if manifiesto is not None else almacen.leer_json_publico(programa.MANIFIESTO),
        votos if votos is not None else Memoria.cargar().votos(),
        lambda nombre: almacen.url_publica(f"{f}/{nombre}"),
    )


@app.get("/api/salud")
def salud() -> dict:
    return {"ok": True}


@app.get("/api/hoy", dependencies=[Depends(autorizado)])
def hoy() -> dict:
    """El programa de hoy; si aún no hay (antes de las 2:17), el de ayer."""
    dia = programa.hoy_local()
    vista = _vista(dia) or _vista(dia - timedelta(days=1))
    if vista is None:
        raise HTTPException(404, "Todavía no hay programa")
    return vista


@app.get("/api/dia/{fecha}", dependencies=[Depends(autorizado)])
def dia(fecha: str) -> dict:
    vista = _vista(_fecha(fecha))
    if vista is None:
        raise HTTPException(404, "Ese día no hubo programa")
    return vista


@app.get("/api/historial", dependencies=[Depends(autorizado)])
def historial(
    hasta: Annotated[str | None, Query()] = None,
    n: Annotated[int, Query(ge=1, le=HISTORIAL_DIAS)] = 20,
) -> dict:
    """Los `n` programas más recientes hasta `hasta` (por defecto, hoy), del más nuevo al más
    viejo y sin pasar de los últimos 90 días (lo que guarda el bucket de audio). `antes` = la
    fecha con la que se pide la página siguiente, o None si ya no hay más."""
    hoy = programa.hoy_local()
    limite = (hoy - timedelta(days=HISTORIAL_DIAS - 1)).isoformat()
    tope = min(_fecha(hasta), hoy).isoformat() if hasta else hoy.isoformat()
    fechas = [f for f in reversed(almacen.nombres_privados("fichas")) if limite <= f <= tope]
    pagina, resto = fechas[:n], fechas[n:]
    if not pagina:
        return {"dias": [], "antes": None}
    fichas = almacen.leer_jsons_privados("fichas", pagina[-1], pagina[0])
    manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    votos = Memoria.cargar().votos()
    vistas = [
        _vista(date.fromisoformat(f["fecha"]), f, manifiesto, votos)
        for f in fichas
        if f.get("fecha")
    ]
    lista = [resumen_dia(v) for v in vistas if v]
    lista.reverse()
    return {"dias": lista, "antes": resto[0] if resto else None}


@app.get("/api/dias", dependencies=[Depends(autorizado)])
def dias(desde: Annotated[str, Query()], hasta: Annotated[str, Query()]) -> list[dict]:
    """Datos definitivos de Garmin por día (actividad y sueño), para gráficas e historial."""
    d, h = _fecha(desde), _fecha(hasta)
    if h < d or (h - d).days >= MAX_DIAS:
        raise HTTPException(400, f"Rango inválido (máximo {MAX_DIAS} días)")
    return almacen.leer_jsons_privados("dias", d.isoformat(), h.isoformat())


@app.get("/api/semana", dependencies=[Depends(autorizado)])
def semana(fecha: Annotated[str | None, Query()] = None) -> dict:
    """La semana (lunes a domingo) que contiene `fecha` (por defecto, hoy): por día y totales
    contra las metas, para la pestaña Progress."""
    hoy = programa.hoy_local()
    lunes = lunes_de(_fecha(fecha) if fecha else hoy)
    domingo = lunes + timedelta(days=6)
    docs = almacen.leer_jsons_privados("dias", lunes.isoformat(), domingo.isoformat())
    return vista_semana(lunes, hoy, docs, ajustes.metas())


Garmin = Literal["garmin"]


class Metas(BaseModel):
    """Lo que la app puede cambiar; lo que no se manda queda igual."""

    pasos_diaria: Annotated[int, Field(ge=1000, le=50000)] | None = None
    calorias_semanal: Annotated[int, Field(ge=5000, le=60000)] | None = None
    ejercicio_dias: Annotated[int, Field(ge=1, le=7)] | None = None
    intensidad_semanal: Annotated[int, Field(ge=10, le=1500)] | Garmin | None = None
    sueno_horas: Annotated[float, Field(ge=4, le=12)] | Garmin | None = None


@app.get("/api/metas", dependencies=[Depends(autorizado)])
def ver_metas() -> dict:
    """Las metas vigentes ("garmin" = la que da Garmin cada día) y las del repo."""
    from snooze.config import metas as de_fabrica

    return {"metas": ajustes.planas(ajustes.metas()), "de_fabrica": ajustes.planas(de_fabrica())}


@app.put("/api/metas", dependencies=[Depends(autorizado)])
def cambiar_metas(m: Metas) -> dict:
    cambios = m.model_dump(exclude_none=True)
    if not cambios:
        raise HTTPException(400, "No hay cambios")
    try:
        vigentes = ajustes.guardar_metas(cambios)
    except RuntimeError as e:
        raise HTTPException(409, str(e)) from None
    return {"metas": ajustes.planas(vigentes)}


class Preferencias(BaseModel):
    """Las de un alcance, completas: lo que no se manda queda vacío."""

    alcance: Literal["siempre", "manana"]
    voz: str | None = None
    copiloto: str | None = None
    actitud: str | None = None
    intensidad: Annotated[int, Field(ge=1, le=6)] | None = None
    temas: Annotated[list[str], Field(max_length=preferencias.MAX_TEMAS)] = []
    cancion: str | None = None


def _proximo() -> date:
    manifiesto = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    return preferencias.proximo_programa(preferencias.ahora(), manifiesto.get("fecha"))


def _con_muestras(vista: dict) -> dict:
    """Agrega la URL de la muestra de cada voz (scripts/muestras_app.py las genera)."""
    todas = [*vista["voces"], *vista.get("copilotos", [])]
    chistes = {
        str(n): [almacen.url_publica(f"muestras/chistes/{n}-{i}.mp3") for i in range(len(lista))]
        for n, lista in estilo.CHISTES.items()
    }
    return {
        **vista,
        "muestras": {v: almacen.url_publica(f"muestras/{v}.mp3") for v in todas},
        "chistes": chistes,
    }


@app.get("/api/preferencias", dependencies=[Depends(autorizado)])
def ver_preferencias() -> dict:
    """Las de siempre, las del próximo programa (si siguen pendientes) y las voces."""
    guardadas, _ = ajustes.leer()
    return _con_muestras(preferencias.para_la_app(guardadas.get("preferencias"), _proximo()))


@app.put("/api/preferencias", dependencies=[Depends(autorizado)])
def cambiar_preferencias(p: Preferencias) -> dict:
    proximo = _proximo()
    try:
        guardadas = preferencias.guardar(p.alcance, p.model_dump(exclude={"alcance"}), proximo)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    except RuntimeError as e:
        raise HTTPException(409, str(e)) from None
    return _con_muestras(preferencias.para_la_app(guardadas, proximo))


@app.get("/api/estudio", dependencies=[Depends(autorizado)])
def ver_estudio() -> dict:
    """Studio: cómo salió el programa de hoy, corridas recientes, costos y avisos."""
    from snooze.config import config

    dia = programa.hoy_local()
    ficha = almacen.leer_json_privado(f"fichas/{dia.isoformat()}.json")
    mes = almacen.leer_jsons_privados("fichas", dia.replace(day=1).isoformat(), dia.isoformat())
    try:
        corridas = acciones.corridas()
    except Exception:  # noqa: BLE001 — sin token o GitHub caído: Studio sale sin corridas
        corridas = None
    try:
        garmin = almacen.actualizado_privado("garmin/garmin_tokens.json")
    except Exception:  # noqa: BLE001
        garmin = None
    vista = estudio.vista_estudio(
        dia, preferencias.ahora(), ficha, mes, corridas, garmin, config()["precios"]
    )
    return {**vista, "podcast": podcast.url_feed()}


class Suscripcion(BaseModel):
    """La suscripción push que da el navegador (PushSubscription.toJSON())."""

    endpoint: Annotated[str, Field(pattern=r"^https://", max_length=1000)]
    keys: dict[str, Annotated[str, Field(max_length=200)]]


@app.get("/api/notificaciones", dependencies=[Depends(autorizado)])
def ver_notificaciones() -> dict:
    """La llave pública para suscribirse y cuántos dispositivos están suscritos."""
    subs, _ = notificaciones.leer()
    return {"publica": notificaciones.publica(), "suscripciones": len(subs)}


@app.post("/api/notificaciones/suscripcion", dependencies=[Depends(autorizado)])
def suscribir(s: Suscripcion) -> dict:
    if not {"p256dh", "auth"} <= set(s.keys):
        raise HTTPException(400, "Suscripción incompleta")
    try:
        n = notificaciones.suscribir(s.model_dump())
    except RuntimeError as e:
        raise HTTPException(409, str(e)) from None
    return {"suscripciones": n}


@app.post("/api/notificaciones/prueba", dependencies=[Depends(autorizado)])
def probar_notificacion() -> dict:
    """Manda una notificación de prueba a todos los dispositivos suscritos."""
    try:
        return notificaciones.enviar(
            "Snooze FM", "Notifications are on. See you tomorrow morning!", "/?tab=studio"
        )
    except RuntimeError:  # sin VAPID_PRIVATE_KEY o SERVICIO_URL
        raise HTTPException(503, "Falta configurar las notificaciones") from None


class Calificacion(BaseModel):
    voto: Literal["down", "up", "favorita", "ninguno"]  # ninguno = quitar el voto
    fecha: str


@app.post("/api/calificar", dependencies=[Depends(autorizado)])
def calificar(c: Calificacion) -> dict:
    """👎 / 👍 / ⭐ a la canción del programa de esa fecha (manda el último voto)."""
    try:
        cancion = flujos.calificar(c.voto, _fecha(c.fecha))
    except LookupError as e:
        raise HTTPException(404, str(e)) from None
    except RuntimeError as e:
        raise HTTPException(503, str(e)) from None
    return {"voto": c.voto, "id": cancion["id"], "titulo": cancion["titulo"]}


@app.post("/api/rehacer", dependencies=[Depends(autorizado)])
def rehacer() -> dict:
    """Regenerar el programa de hoy (parte A + B forzadas) con los datos de este momento."""
    return _lanzar("rehacer")


@app.get("/api/rehacer", dependencies=[Depends(autorizado)])
def estado_rehacer() -> dict:
    try:
        return {"corrida": acciones.ultima_corrida("rehacer")}
    except acciones.SinToken:
        raise HTTPException(503, "Falta configurar el token de GitHub") from None
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"GitHub no respondió: {type(e).__name__}") from None


@app.post("/api/programar/cancion", dependencies=[Depends(autorizado_o_scheduler)])
def programar_cancion() -> dict:
    """La llama Cloud Scheduler a las 10 p.m.: elige la canción de mañana."""
    return _lanzar("cancion")


@app.post("/api/precarga", dependencies=[Depends(autorizado)])
def precarga() -> dict:
    """La llama la automatización del cargador después de abrir y pausar la canción de
    mañana: así el atajo de la alarma solo le da Play (sin desbloquear)."""
    from datetime import datetime

    m = almacen.leer_json_publico(flujos.MANANA) or {}
    if not m.get("cancion"):
        raise HTTPException(404, "Todavía no hay canción para mañana")
    m["precargada"] = datetime.now(preferencias.ahora().tzinfo).isoformat(timespec="seconds")
    almacen.subir_json_publico(flujos.MANANA, m)
    # Si la parte A de ese día ya salió (te dormiste tarde), se marca también en hoy.json.
    hoy = almacen.leer_json_publico(programa.MANIFIESTO) or {}
    if (
        hoy.get("fecha") == m["fecha"]
        and (hoy.get("cancion") or {}).get("url") == m["cancion"]["url"]
    ):
        hoy["precargada"] = "si"
        almacen.subir_json_publico(programa.MANIFIESTO, hoy)
    return {"fecha": m["fecha"], "cancion": m["cancion"]}


@app.post("/api/programar/parte-a", dependencies=[Depends(autorizado_o_scheduler)])
def programar_parte_a() -> dict:
    """La llama Cloud Scheduler de madrugada: lanza la parte A (si ya está, no hace nada)."""
    return _lanzar("parte-a")


class CuerpoParteB(BaseModel):
    inicio_a: int | None = None  # epoch en segundos de cuando empezó a sonar la A


@app.post("/api/parte-b", dependencies=[Depends(autorizado)])
def lanzar_parte_b(cuerpo: CuerpoParteB) -> dict:
    """La app nativa la llama al detener la alarma: lanza la parte B (origen "app")."""
    # GitHub solo acepta strings en los inputs; sin inicio, la clave se omite.
    inputs = None if cuerpo.inicio_a is None else {"inicio_a": str(cuerpo.inicio_a)}
    try:
        acciones.lanzar("parte-b", inputs)
    except acciones.SinToken:
        raise HTTPException(503, "Falta configurar el token de GitHub") from None
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"No se pudo lanzar: {type(e).__name__}") from None
    return {"lanzada": "parte-b"}


@app.get("/api/nativo", dependencies=[Depends(autorizado)])
def nativo() -> dict:
    """Las URLs públicas que la app nativa lee sin pasar por la API."""
    return {
        "manifiesto": almacen.url_publica(programa.MANIFIESTO),
        "manana": almacen.url_publica(flujos.MANANA),
        "version_api": 1,
    }


class AppWeb(StaticFiles):
    """La app compilada. index.html nunca se guarda en caché (así cada despliegue llega en
    cuanto se abre la app); los assets llevan hash en el nombre y se guardan un año."""

    async def get_response(self, path: str, scope):
        r = await super().get_response(path, scope)
        if path.replace("\\", "/").startswith("assets/"):
            r.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            r.headers["Cache-Control"] = "no-cache"
        return r


_APP_WEB = Path(os.getenv("SNOOZE_APP_WEB", RAIZ / "app" / "dist"))
if _APP_WEB.is_dir():  # la app web compilada; en desarrollo puede no existir
    app.mount("/", AppWeb(directory=_APP_WEB, html=True), name="app")
