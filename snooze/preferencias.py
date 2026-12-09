"""Preferencias del programa, elegidas desde la app (en `ajustes/ajustes.json`, clave
"preferencias").

Dos alcances:
  siempre   valen hasta que se cambien
  manana    solo para el próximo programa: se guardan con su fecha y después ya no cuentan

Campos (los dos alcances tienen los mismos):
  voz       una de config voz.opciones; None = la rotación diaria de siempre; "off" = sin
            locutora (el programa sale solo con el co-locutor)
  copiloto  una de config voz.copilotos_disponibles; None = la rotación; "off" = sin
            co-locutor (programa a una voz). Las dos en "off" no se puede
  actitud   cómo tratan a Cesar: roast / motivate / kind / chill / chaos (snooze/estilo.py)
  intensidad  qué tan pesado es el humor, de 1 (Clean) a 6 (After Dark, 18+)
  temas     temas preferidos, como tendencia y no restricción: el guion se inclina a ellos
            al elegir la efeméride, el ejemplo de la palabra y los comentarios
  cancion   pedido libre de canción: un artista, una canción o un mood

Para un día, cada campo de "manana" (si es de ese día y no está vacío) reemplaza al de
"siempre". Si los ajustes no se pueden leer, el programa sale sin preferencias.
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from snooze import ajustes, estilo
from snooze.config import config

ALCANCES = ("siempre", "manana")
MAX_TEMAS = 8
MAX_TEXTO = 80
VACIAS = {
    "voz": None,
    "copiloto": None,
    "actitud": None,
    "intensidad": None,
    "temas": [],
    "cancion": None,
}
APAGADO = "off"


def voces() -> list[str]:
    return sorted(config()["voz"]["opciones"])


def copilotos() -> list[str]:
    c = config()["voz"]
    return list(c.get("copilotos_disponibles") or c["copilotos"])


def _texto(valor) -> str | None:
    texto = " ".join(str(valor or "").split())[:MAX_TEXTO]
    return texto or None


def limpiar(prefs: dict | None) -> dict:
    """Las preferencias en forma canónica. Lanza ValueError con una voz desconocida."""
    prefs = prefs or {}
    voz = prefs.get("voz") or None
    if voz is not None and voz not in [*voces(), APAGADO]:
        raise ValueError(f"Voz desconocida: {voz}")
    copiloto = prefs.get("copiloto") or None
    if copiloto is not None and copiloto not in [*copilotos(), APAGADO]:
        raise ValueError(f"Voz de co-locutor desconocida: {copiloto}")
    if voz == APAGADO and copiloto == APAGADO:
        raise ValueError("Al menos una de las dos voces tiene que estar encendida")
    from snooze.estilo import ACTITUDES, NIVELES

    actitud = prefs.get("actitud") or None
    if actitud is not None and actitud not in ACTITUDES:
        raise ValueError(f"Actitud desconocida: {actitud}")
    intensidad = prefs.get("intensidad") or None
    if intensidad is not None and intensidad not in NIVELES:
        raise ValueError(f"Intensidad fuera de rango: {intensidad}")
    temas: list[str] = []
    for t in prefs.get("temas") or []:
        t = _texto(t)
        if t and t.lower() not in {x.lower() for x in temas}:
            temas.append(t)
    return {
        "voz": voz,
        "copiloto": copiloto,
        "actitud": actitud,
        "intensidad": intensidad,
        "temas": temas[:MAX_TEMAS],
        "cancion": _texto(prefs.get("cancion")),
    }


def proximo_programa(ahora: datetime, fecha_publicada: str | None) -> date:
    """La fecha del próximo programa: hoy si la parte A de hoy aún no se generó (de
    madrugada), si no mañana. Es la fecha que recibe una preferencia "solo mañana"."""
    hoy = ahora.date()
    return hoy if fecha_publicada != hoy.isoformat() else hoy + timedelta(days=1)


def del_dia(guardadas: dict | None, dia: date) -> dict:
    """Las que valen para el programa de `dia`."""
    guardadas = guardadas or {}
    vigentes = limpiar(guardadas.get("siempre"))
    manana = guardadas.get("manana") or {}
    if manana.get("fecha") == dia.isoformat():
        for campo, valor in limpiar(manana).items():
            if valor:
                vigentes[campo] = valor
    return vigentes


def para_la_app(guardadas: dict | None, proximo: date) -> dict:
    """Lo que ve la app: las de siempre y las de mañana solo si siguen pendientes."""
    guardadas = guardadas or {}
    manana = guardadas.get("manana") or {}
    pendiente = manana.get("fecha", "") >= proximo.isoformat()
    return {
        "siempre": limpiar(guardadas.get("siempre")),
        "manana": limpiar(manana) if pendiente else dict(VACIAS),
        "proximo": proximo.isoformat(),
        "voces": voces(),
        "copilotos": copilotos(),
        "actitudes": estilo.ACTITUDES,
        "niveles": {str(k): v for k, v in estilo.NIVELES.items()},
        "estilo_por_defecto": estilo.por_defecto(),
    }


def leer_del_dia(dia: date, almacen=None) -> dict:
    """Las del día desde el bucket; si no se pueden leer, ninguna (el programa sale igual)."""
    try:
        guardadas, _ = ajustes.leer(almacen)
    except Exception as e:  # noqa: BLE001
        print(f"⚠ No se pudieron leer las preferencias ({type(e).__name__}): sin preferencias")
        return dict(VACIAS)
    return del_dia(guardadas.get("preferencias"), dia)


def guardar(alcance: str, prefs: dict, proximo: date, almacen=None) -> dict:
    """Reemplaza las preferencias de un alcance. "manana" queda con la fecha del próximo
    programa; vacías, se borran. Devuelve lo guardado (todas las preferencias)."""
    if alcance not in ALCANCES:
        raise ValueError(f"Alcance desconocido: {alcance}")
    nuevas = limpiar(prefs)

    def cambiar(datos: dict) -> None:
        todas = dict(datos.get("preferencias") or {})
        if alcance == "manana":
            todas["manana"] = {**nuevas, "fecha": proximo.isoformat()}
        else:
            todas["siempre"] = nuevas
        todas = {a: p for a, p in todas.items() if any(p.get(c) for c in VACIAS)}
        datos["preferencias"] = todas

    return ajustes.escribir(cambiar, almacen).get("preferencias") or {}


def locutores(prefs: dict, dia) -> dict:
    """Quién conduce el programa de `dia` según las preferencias: {"host": voz} y, si es
    a dos voces, también "cohost". Con la locutora apagada, conduce el co-locutor solo.
    Si "manana" apaga una y "siempre" la otra, gana lo de mañana (la otra se enciende)."""
    from snooze.voz import copiloto_del_dia, voz_del_dia

    voz, copiloto = prefs.get("voz"), prefs.get("copiloto")
    if voz == APAGADO and copiloto == APAGADO:
        copiloto = None
    host = None if voz == APAGADO else voz or voz_del_dia(dia, config()["voz"]["opciones"])
    cohost = None if copiloto == APAGADO else copiloto or copiloto_del_dia(dia)
    if host is None:
        return {"host": cohost}
    return {"host": host, "cohost": cohost} if cohost else {"host": host}


def ahora() -> datetime:
    return datetime.now(ZoneInfo(config()["zona_horaria"]))
