"""Google Cloud Storage: audios públicos (ruta secreta, sin caché) y archivos privados.

Credenciales: en Actions, la federación con GitHub (sin llaves); en local,
`gcloud auth application-default login`.
"""

import json
from functools import cache
from pathlib import Path

from google.cloud import storage

from snooze.config import requerida


@cache
def _cliente() -> storage.Client:
    return storage.Client(project="snooze-fm")


def _blob(bucket: str, ruta: str) -> storage.Blob:
    return _cliente().bucket(bucket).blob(ruta)


def descargar_privado(ruta: str, destino: Path) -> bool:
    """Baja un archivo del bucket privado. Devuelve False si no existe."""
    blob = _blob(requerida("PRIVATE_BUCKET"), ruta)
    if not blob.exists():
        return False
    destino.parent.mkdir(parents=True, exist_ok=True)
    blob.download_to_filename(str(destino))
    return True


def subir_privado(origen: Path, ruta: str) -> None:
    _blob(requerida("PRIVATE_BUCKET"), ruta).upload_from_filename(str(origen))


def leer_json_privado(ruta: str):
    """JSON del bucket privado, o None si no existe."""
    blob = _blob(requerida("PRIVATE_BUCKET"), ruta)
    return json.loads(blob.download_as_text(encoding="utf-8")) if blob.exists() else None


def escribir_json_privado(ruta: str, datos) -> None:
    _blob(requerida("PRIVATE_BUCKET"), ruta).upload_from_string(
        json.dumps(datos, ensure_ascii=False, indent=1), content_type="application/json")


def subir_audio(origen: Path, nombre: str) -> str:
    """Sube un audio bajo la carpeta secreta, sin caché, y devuelve su URL pública."""
    bucket, prefijo = requerida("AUDIO_BUCKET"), requerida("AUDIO_PREFIX")
    blob = _blob(bucket, f"{prefijo}/{nombre}")
    blob.cache_control = "no-store"  # la parte B se regenera cada mañana: nunca servir una vieja
    blob.upload_from_filename(str(origen), content_type="audio/mpeg")
    return f"https://storage.googleapis.com/{bucket}/{prefijo}/{nombre}"


def subir_json_publico(nombre: str, datos) -> str:
    """JSON bajo la carpeta secreta del bucket público, sin caché (el atajo lo lee)."""
    bucket, prefijo = requerida("AUDIO_BUCKET"), requerida("AUDIO_PREFIX")
    blob = _blob(bucket, f"{prefijo}/{nombre}")
    blob.cache_control = "no-store"
    blob.upload_from_string(json.dumps(datos, ensure_ascii=False, indent=1),
                            content_type="application/json")
    return f"https://storage.googleapis.com/{bucket}/{prefijo}/{nombre}"


def leer_json_publico(nombre: str):
    blob = _blob(requerida("AUDIO_BUCKET"), f"{requerida('AUDIO_PREFIX')}/{nombre}")
    return json.loads(blob.download_as_text(encoding="utf-8")) if blob.exists() else None
