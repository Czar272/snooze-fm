"""Fase 0 — muestras de voces Google Cloud TTS Chirp 3 HD (en-US) para elegir la locutora.

Necesita una API key de Google Cloud con la API Text-to-Speech activada,
en la variable GOOGLE_TTS_API_KEY o en el archivo .env (ignorado por git):
    GOOGLE_TTS_API_KEY=...

Genera un MP3 por voz en out/voces/ con la misma frase, para compararlas.
Uso:  python scripts/muestras_voz.py [FEMALE|MALE|ALL]   (por defecto FEMALE)
"""

import base64
import os
import sys
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
OUT_DIR = RAIZ / "out" / "voces"
API = "https://texttospeech.googleapis.com/v1"

FRASE = (
    "Good morning, Cesar! It's six-thirty, it's seventy-one degrees in Guatemala City, "
    "and you slept seven hours and twelve minutes. Not bad, not bad at all. "
    "You're forty-two hundred calories short of this week's goal, so today's the day "
    "to lace up those running shoes. And speaking of getting up... here's Bill Withers "
    "to remind you that it's going to be a lovely day."
)


def api_key() -> str:
    clave = os.getenv("GOOGLE_TTS_API_KEY")
    env = RAIZ / ".env"
    if not clave and env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            if linea.startswith("GOOGLE_TTS_API_KEY="):
                clave = linea.split("=", 1)[1].strip().strip('"')
    if not clave:
        sys.exit("Falta GOOGLE_TTS_API_KEY (variable de entorno o línea en .env).")
    return clave


def main() -> None:
    genero = (sys.argv[1] if len(sys.argv) > 1 else "FEMALE").upper()
    clave = api_key()
    r = requests.get(f"{API}/voices", params={"languageCode": "en-US", "key": clave}, timeout=30)
    r.raise_for_status()
    voces = sorted(
        (
            v
            for v in r.json().get("voices", [])
            if "Chirp3-HD" in v["name"] and (genero == "ALL" or v.get("ssmlGender") == genero)
        ),
        key=lambda v: v["name"],
    )
    if not voces:
        sys.exit("No se encontraron voces Chirp 3 HD en-US.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total = 0
    for v in voces:
        cuerpo = {
            "input": {"text": FRASE},
            "voice": {"languageCode": "en-US", "name": v["name"]},
            "audioConfig": {"audioEncoding": "MP3"},
        }
        s = requests.post(f"{API}/text:synthesize", params={"key": clave}, json=cuerpo, timeout=60)
        if not s.ok:
            print(f"  ⚠ {v['name']}: {s.status_code} {s.text[:200]}")
            continue
        nombre = v["name"].split("-")[-1]  # en-US-Chirp3-HD-Aoede → Aoede
        (OUT_DIR / f"{nombre}.mp3").write_bytes(base64.b64decode(s.json()["audioContent"]))
        total += len(FRASE)
        print(f"  ✔ {nombre} ({v.get('ssmlGender')})")
    print(f"\n{len(voces)} voces · {total:,} caracteres usados (gratis hasta 1 millón/mes).")
    print(f"Escúchalas en: {OUT_DIR}")


if __name__ == "__main__":
    main()
