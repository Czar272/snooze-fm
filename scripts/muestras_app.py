"""Muestras de las voces para la pantalla Preferences (botón ▶ junto a cada voz).

Sintetiza una frase corta con cada voz de config.yaml (voz.opciones y las del co-locutor,
voz.copilotos_disponibles), diciendo su nombre,
y la sube a la carpeta secreta del bucket público como muestras/<Voz>.mp3. Se corre una
vez, o cuando cambian las voces:  python scripts/muestras_app.py
Los chistes de muestra por intensidad (snooze/estilo.py):  python scripts/muestras_app.py --chistes
"""

import sys
import tempfile
from pathlib import Path

from snooze import almacen
from snooze.config import config
from snooze.estilo import CHISTES
from snooze.voz import sintetizar

FRASE = (
    "Good morning, Cesar! I'm {voz}, and this is Snooze FM. "
    "It's a sunny 22 degrees in Guatemala City, and you slept a solid seven hours. "
    "Let's make today a good one."
)


def chistes(tmp: str) -> None:
    """El banco de chistes por nivel (▶ de la intensidad en Preferences), alternando voces."""
    voces = ["Callirrhoe", "Charon"]
    for nivel, lista in CHISTES.items():
        for i, texto in enumerate(lista):
            mp3 = Path(tmp) / f"chiste-{nivel}-{i}.mp3"
            sintetizar(texto, voces[i % 2], mp3)
            almacen.subir_audio(mp3, f"muestras/chistes/{nivel}-{i}.mp3")
        print(f"✔ chistes nivel {nivel}: {len(lista)}")


def main() -> None:
    if "--chistes" in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            chistes(tmp)
        return
    c = config()["voz"]
    voces = sorted(set(c["opciones"]) | set(c.get("copilotos_disponibles") or c["copilotos"]))
    with tempfile.TemporaryDirectory() as tmp:
        for voz in voces:
            mp3 = Path(tmp) / f"{voz}.mp3"
            sintetizar(FRASE.format(voz=voz), voz, mp3)
            print(f"✔ {voz}: {almacen.subir_audio(mp3, f'muestras/{voz}.mp3').rsplit('/', 2)[-2:]}")
    print(f"{len(voces)} muestras · {len(voces) * len(FRASE):,} caracteres aprox.")


if __name__ == "__main__":
    main()
