"""Google Cloud Storage: audios públicos (ruta secreta, sin caché) y archivos privados.

Credenciales: en Actions, la federación con GitHub (sin llaves); en local,
`gcloud auth application-default login`.

Modo ensayo (activar_ensayo / SNOOZE_ENSAYO=1): todo se lee y escribe bajo una carpeta
`ensayo/` (pública y privada), así se puede probar sin tocar el programa real. Los
tokens de Garmin son la excepción: son los mismos (`garmin/`).
"""

import json
import os
from functools import cache
from pathlib import Path

from google.api_core.exceptions import NotFound, PreconditionFailed
from google.cloud import storage

from snooze.config import requerida


@cache
def _cliente() -> storage.Client:
    return storage.Client(project="snooze-fm")


def _blob(bucket: str, ruta: str) -> storage.Blob:
    return _cliente().bucket(bucket).blob(ruta)


ENSAYO = "ensayo"
COMPARTIDO_EN_ENSAYO = ("garmin/",)  # lo que el ensayo usa igual que el programa real


def activar_ensayo() -> None:
    os.environ["SNOOZE_ENSAYO"] = "1"


def en_ensayo() -> bool:
    return os.environ.get("SNOOZE_ENSAYO") == "1"


def ruta_privada(ruta: str) -> str:
    if en_ensayo() and not ruta.startswith(COMPARTIDO_EN_ENSAYO):
        return f"{ENSAYO}/{ruta}"
    return ruta


def carpeta_publica() -> str:
    prefijo = requerida("AUDIO_PREFIX")
    return f"{prefijo}/{ENSAYO}" if en_ensayo() else prefijo


def _privado(ruta: str) -> storage.Blob:
    return _blob(requerida("PRIVATE_BUCKET"), ruta_privada(ruta))


def descargar_privado(ruta: str, destino: Path) -> int:
    """Baja un archivo del bucket privado. Devuelve su versión (generation), o 0 si no existe."""
    blob = _privado(ruta)
    try:
        datos = blob.download_as_bytes()
    except NotFound:
        return 0
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    return blob.generation


def subir_privado(origen: Path, ruta: str, si_version: int | None = None) -> int:
    """Sube un archivo. Con `si_version`, solo si nadie lo cambió desde esa versión
    (si no, ConflictoDeVersion). Devuelve la versión nueva."""
    blob = _privado(ruta)
    blob.upload_from_filename(str(origen), if_generation_match=si_version)
    return blob.generation


def leer_json_privado(ruta: str):
    """JSON del bucket privado, o None si no existe."""
    blob = _privado(ruta)
    return json.loads(blob.download_as_text(encoding="utf-8")) if blob.exists() else None


# Otro proceso escribió el archivo entre nuestra lectura y nuestra escritura.
ConflictoDeVersion = PreconditionFailed


def leer_json_privado_con_version(ruta: str):
    """(datos, versión) del bucket privado; (None, 0) si no existe.

    La versión es la "generation" de Cloud Storage: escribir con ella falla si alguien
    más escribió en medio (ver escribir_json_privado).
    """
    blob = _privado(ruta)
    try:
        texto = blob.download_as_text(encoding="utf-8")
    except NotFound:
        return None, 0
    return json.loads(texto), blob.generation


def escribir_json_privado(ruta: str, datos, si_version: int | None = None) -> None:
    """Escribe el JSON. Con `si_version`, solo si el archivo sigue en esa versión
    (0 = solo si no existe); si no, lanza ConflictoDeVersion."""
    _privado(ruta).upload_from_string(
        json.dumps(datos, ensure_ascii=False, indent=1),
        content_type="application/json",
        if_generation_match=si_version,
    )


def subir_audio(origen: Path, nombre: str) -> str:
    """Sube un audio bajo la carpeta secreta, sin caché, y devuelve su URL pública."""
    bucket, prefijo = requerida("AUDIO_BUCKET"), carpeta_publica()
    blob = _blob(bucket, f"{prefijo}/{nombre}")
    blob.cache_control = "no-store"  # la parte B se regenera cada mañana: nunca servir una vieja
    blob.upload_from_filename(str(origen), content_type="audio/mpeg")
    return f"https://storage.googleapis.com/{bucket}/{prefijo}/{nombre}"


def subir_json_publico(nombre: str, datos) -> str:
    """JSON bajo la carpeta secreta del bucket público, sin caché (el atajo lo lee)."""
    bucket, prefijo = requerida("AUDIO_BUCKET"), carpeta_publica()
    blob = _blob(bucket, f"{prefijo}/{nombre}")
    blob.cache_control = "no-store"
    blob.upload_from_string(
        json.dumps(datos, ensure_ascii=False, indent=1), content_type="application/json"
    )
    return f"https://storage.googleapis.com/{bucket}/{prefijo}/{nombre}"


def leer_json_publico(nombre: str):
    blob = _blob(requerida("AUDIO_BUCKET"), f"{carpeta_publica()}/{nombre}")
    return json.loads(blob.download_as_text(encoding="utf-8")) if blob.exists() else None
