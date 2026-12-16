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
    # la A de la noche, sin forzar (no hace nada si ya está); la lanza Cloud Scheduler
    "parte-a": ("parte_a.yml", {"origen": "scheduler"}),
    # la canción de mañana (10 p.m.), para la precarga al conectar el cargador
    "cancion": ("cancion.yml", {}),
    # la B disparada por la app nativa al detener la alarma (espera el sueño, como el atajo)
    "parte-b": ("parte_b.yml", {"origen": "app"}),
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


def lanzar(accion: str, inputs: dict | None = None) -> None:
    """Lanza el workflow de `accion`; los `inputs` se mezclan sobre los fijos de ACCIONES."""
    archivo, fijos = ACCIONES[accion]
    inputs = {**fijos, **(inputs or {})}
    r = requests.post(
        f"{API}/repos/{REPO}/actions/workflows/{archivo}/dispatches",
        json={"ref": "main", "inputs": inputs},
        headers=_cabeceras(),
        timeout=15,
    )
    if r.status_code != 204:
        raise RuntimeError(f"GitHub respondió {r.status_code}")


def corridas(n: int = 12) -> list[dict]:
    """Las corridas más recientes de los workflows del programa (parte A, B y rebuild),
    para Studio. Se piden por workflow: las de CI y despliegue no interesan aquí."""
    salida = []
    for archivo in ("parte_a.yml", "parte_b.yml", "rehacer.yml"):
        r = requests.get(
            f"{API}/repos/{REPO}/actions/workflows/{archivo}/runs",
            params={"per_page": n},
            headers=_cabeceras(),
            timeout=15,
        )
        r.raise_for_status()
        for c in r.json().get("workflow_runs") or []:
            salida.append(
                {
                    "nombre": c.get("name"),
                    "evento": c.get("event"),
                    "estado": c.get("status"),
                    "resultado": c.get("conclusion"),
                    "creada": c.get("created_at"),
                    "actualizada": c.get("updated_at"),
                    "url": c.get("html_url"),
                }
            )
    return sorted(salida, key=lambda c: c["creada"] or "", reverse=True)[:n]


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
