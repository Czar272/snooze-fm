"""Configuración: config.yaml, metas.yaml y variables de entorno (.env en local, secretos en Actions)."""

import os
from functools import cache
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def _cargar_env() -> None:
    """Carga .env si existe, sin pisar variables ya definidas (en Actions mandan los secretos)."""
    env = RAIZ / ".env"
    if not env.exists():
        return
    for linea in env.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"'))


_cargar_env()


def requerida(nombre: str) -> str:
    valor = os.getenv(nombre)
    if not valor:
        raise RuntimeError(f"Falta la variable {nombre} (en .env local o secreto de GitHub)")
    return valor


def url_servicio() -> str:
    """URL base del servicio en Cloud Run (variable SERVICIO_URL, sin "/" final). Vacía si falta."""
    return os.getenv("SERVICIO_URL", "").rstrip("/")


@cache
def config() -> dict:
    return yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))


@cache
def metas() -> dict:
    return yaml.safe_load((RAIZ / "metas.yaml").read_text(encoding="utf-8"))
