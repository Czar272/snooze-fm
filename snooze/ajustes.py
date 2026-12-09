"""Ajustes que se cambian desde la app (bucket privado `ajustes/ajustes.json`).

Las metas (y las preferencias del programa, ver preferencias.py): `metas.yaml` del repo tiene los valores por defecto y la app guarda
encima solo lo que se cambió. Todo el sistema (guion, semana, Progress) usa `metas()`,
que combina las dos; si el bucket no responde, valen las del repo.

Metas editables (nombre plano → ruta en metas.yaml):
  pasos_diaria        pasos.diaria                    número
  calorias_semanal    calorias.semanal                número
  ejercicio_dias      ejercicio.dias_por_semana       1 a 7
  intensidad_semanal  minutos_intensidad.semanal      número o "garmin" (la de Garmin)
  sueno_horas         sueno.horas                     número o "garmin" (sleep need)
"""

import copy
from datetime import datetime
from zoneinfo import ZoneInfo

from snooze import config

RUTA = "ajustes/ajustes.json"
EDITABLES = {
    "pasos_diaria": ("pasos", "diaria"),
    "calorias_semanal": ("calorias", "semanal"),
    "ejercicio_dias": ("ejercicio", "dias_por_semana"),
    "intensidad_semanal": ("minutos_intensidad", "semanal"),
    "sueno_horas": ("sueno", "horas"),
}


def _almacen():
    from snooze import almacen  # import tardío: los tests no necesitan Google Cloud

    return almacen


def aplicar(base: dict, ajustes: dict | None) -> dict:
    """metas.yaml con los cambios de la app encima (sin tocar `base`)."""
    metas = copy.deepcopy(base)
    for nombre, valor in ((ajustes or {}).get("metas") or {}).items():
        if nombre in EDITABLES:
            seccion, clave = EDITABLES[nombre]
            metas.setdefault(seccion, {})[clave] = valor
    return metas


def planas(metas: dict) -> dict:
    """Las metas editables con su nombre plano (para la app)."""
    return {n: metas.get(s, {}).get(c) for n, (s, c) in EDITABLES.items()}


def leer(almacen=None) -> tuple[dict, int]:
    almacen = almacen or _almacen()
    datos, version = almacen.leer_json_privado_con_version(RUTA)
    return datos or {}, version


def metas(almacen=None) -> dict:
    """Las metas vigentes. Si los ajustes no se pueden leer, las del repo."""
    try:
        ajustes, _ = leer(almacen)
    except Exception as e:  # noqa: BLE001 — sin ajustes, el programa sale con las del repo
        print(f"⚠ No se pudieron leer los ajustes ({type(e).__name__}): metas del repo")
        ajustes = {}
    return aplicar(config.metas(), ajustes)


def guardar_metas(cambios: dict, almacen=None) -> dict:
    """Guarda las metas que cambiaron (ya validadas) y devuelve las vigentes.

    Un valor igual al del repo se quita de los ajustes (vuelve al de fábrica).
    """
    desconocidas = set(cambios) - set(EDITABLES)
    if desconocidas:
        raise ValueError(f"Metas desconocidas: {sorted(desconocidas)}")
    base = planas(config.metas())

    def cambiar(ajustes: dict) -> None:
        propias = {**(ajustes.get("metas") or {}), **cambios}
        ajustes["metas"] = {n: v for n, v in propias.items() if v != base.get(n)}

    return aplicar(config.metas(), escribir(cambiar, almacen))


def escribir(cambiar, almacen=None) -> dict:
    """Lee los ajustes, aplica `cambiar(ajustes)` y los guarda; devuelve lo guardado.

    Escritura condicional: si otro proceso escribió en medio, se reintenta una vez sobre
    lo nuevo (así guardar metas no pisa unas preferencias, ni al revés).
    """
    almacen = almacen or _almacen()
    for _ in range(2):
        ajustes, version = leer(almacen)
        cambiar(ajustes)
        zona = ZoneInfo(config.config()["zona_horaria"])
        ajustes["actualizado"] = datetime.now(zona).isoformat(timespec="seconds")
        try:
            almacen.escribir_json_privado(RUTA, ajustes, si_version=version)
            return ajustes
        except almacen.ConflictoDeVersion:
            continue
    raise RuntimeError("Los ajustes cambiaron mientras se guardaban; intenta de nuevo")
