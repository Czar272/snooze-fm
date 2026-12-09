"""Lanzar workflows de GitHub Actions desde la API (botón de la app y Cloud Scheduler).

El token (GITHUB_TOKEN) es de grano fino, solo de este repo y solo con permiso de Actions;
vive en Secret Manager y Cloud Run lo entrega como variable de entorno.
"""

import os

import requests

API = "https://api.github.com"
REPO = os.getenv("GITHUB_REPO", "Czar272/snooze-fm")

# Lo que la API deja lanzar: nombre público → (archivo del workflow, inputs).
ACCIONES = {
    "rehacer": ("rehacer.yml", {}),  # regenerar el programa de hoy (A + B)
    "parte-a": ("parte_a.yml", {}),  # la A de la noche, sin forzar (no hace nada si ya está)
}


class SinToken(RuntimeError):
    pass


def _cabeceras() -> dict:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        raise SinToken("Falta GITHUB_TOKEN")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def lanzar(accion: str) -> None:
    archivo, inputs = ACCIONES[accion]
    r = requests.post(
        f"{API}/repos/{REPO}/actions/workflows/{archivo}/dispatches",
        json={"ref": "main", "inputs": inputs},
        headers=_cabeceras(),
        timeout=15,
    )
    if r.status_code != 204:
        raise RuntimeError(f"GitHub respondió {r.status_code}")


def ultima_corrida(accion: str) -> dict | None:
    """Estado de la corrida más reciente: queued / in_progress / completed (+ conclusion)."""
    archivo, _ = ACCIONES[accion]
    r = requests.get(
        f"{API}/repos/{REPO}/actions/workflows/{archivo}/runs",
        params={"per_page": 1},
        headers=_cabeceras(),
        timeout=15,
    )
    r.raise_for_status()
    corridas = r.json().get("workflow_runs") or []
    if not corridas:
        return None
    c = corridas[0]
    return {
        "estado": c.get("status"),
        "resultado": c.get("conclusion"),
        "creada": c.get("created_at"),
        "actualizada": c.get("updated_at"),
    }
