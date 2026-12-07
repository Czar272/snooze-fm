"""Fase 0 — prueba de garminconnect.

Inicia sesión en Garmin Connect, lee lo que snooze-fm necesita y lo muestra:
  - Ayer: pasos (y meta), calorías activas/totales, minutos de intensidad, actividades
  - Anoche: sueño (duración, puntaje, hora de despertar y si ya está "confirmado")

La primera vez pide correo, contraseña y (si aplica) el código MFA.
Después guarda tokens en ~/.garminconnect y ya no pide nada (duran ~1 año).
Las respuestas completas quedan en out/garmin/ (ignorado por git) para revisarlas.

Uso:  python scripts/prueba_garmin.py
"""

import json
import os
import sys
from datetime import date, datetime, timedelta
from getpass import getpass
from pathlib import Path

try:
    from garminconnect import Garmin
except ImportError:
    sys.exit("Falta la librería. Corre: pip install -r requirements.txt")

TOKENSTORE = os.path.expanduser(os.getenv("GARMINTOKENS", "~/.garminconnect"))
OUT_DIR = Path(__file__).resolve().parent.parent / "out" / "garmin"


def conectar() -> Garmin:
    """Usa los tokens guardados; si no hay o caducaron, pide credenciales."""
    try:
        api = Garmin()
        api.login(TOKENSTORE)
        print(f"✔ Sesión iniciada con tokens guardados ({TOKENSTORE})")
        return api
    except Exception as e:  # noqa: BLE001 — cualquier fallo → login completo
        print(f"No hay tokens válidos ({type(e).__name__}). Inicio de sesión con credenciales.")

    email = input("Correo de Garmin: ").strip()
    password = getpass("Contraseña de Garmin (no se muestra): ")
    api = Garmin(email=email, password=password,
                 prompt_mfa=lambda: input("Código MFA (si te llegó uno): ").strip())
    api.login()
    try:
        api.garth.dump(TOKENSTORE)  # versiones nuevas también lo guardan solas
    except Exception:  # noqa: BLE001
        pass
    print(f"✔ Sesión iniciada. Tokens guardados en {TOKENSTORE}")
    return api


def guardar(nombre: str, datos) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{nombre}.json").write_text(
        json.dumps(datos, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def intentar(etiqueta: str, fn):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ No se pudo leer {etiqueta}: {type(e).__name__}: {e}")
        return None


def minutos(segundos):
    if not segundos:
        return "—"
    h, m = divmod(int(segundos) // 60, 60)
    return f"{h} h {m:02d} min"


def main() -> None:
    api = conectar()
    hoy = date.today()
    ayer = hoy - timedelta(days=1)

    # --- Ayer: actividad del día ---
    print(f"\n=== Ayer ({ayer.isoformat()}) ===")
    stats = intentar("estadísticas", lambda: api.get_stats(ayer.isoformat()))
    if stats:
        guardar(f"stats_{ayer}", stats)
        print(f"  Pasos:              {stats.get('totalSteps')} / meta {stats.get('dailyStepGoal')}")
        print(f"  Calorías activas:   {stats.get('activeKilocalories')}")
        print(f"  Calorías totales:   {stats.get('totalKilocalories')}")
        print(f"  Min. intensidad:    moderados {stats.get('moderateIntensityMinutes')}, "
              f"vigorosos {stats.get('vigorousIntensityMinutes')} "
              f"(meta semanal {stats.get('intensityMinutesGoal')})")
        print(f"  Estrés promedio:    {stats.get('averageStressLevel')}")
        print(f"  Body Battery:       máx {stats.get('bodyBatteryHighestValue')}, "
              f"mín {stats.get('bodyBatteryLowestValue')}")

    actividades = intentar("actividades",
                           lambda: api.get_activities_by_date(ayer.isoformat(), ayer.isoformat()))
    if actividades is not None:
        guardar(f"actividades_{ayer}", actividades)
        if not actividades:
            print("  Actividades:        ninguna registrada")
        for a in actividades:
            tipo = (a.get("activityType") or {}).get("typeKey")
            print(f"  Actividad:          {a.get('activityName')} ({tipo}) · "
                  f"{minutos(a.get('duration'))} · {a.get('calories')} kcal")

    # --- Anoche: sueño (se registra con la fecha de HOY, el día en que despiertas) ---
    print(f"\n=== Sueño de anoche (registro del {hoy.isoformat()}) ===")
    sueno = intentar("sueño", lambda: api.get_sleep_data(hoy.isoformat()))
    if sueno:
        guardar(f"sueno_{hoy}", sueno)
        dto = sueno.get("dailySleepDTO") or {}
        puntaje = ((dto.get("sleepScores") or {}).get("overall") or {}).get("value")
        fin = dto.get("sleepEndTimestampLocal")
        print(f"  Dormido:            {minutos(dto.get('sleepTimeSeconds'))}")
        print(f"  Profundo / REM:     {minutos(dto.get('deepSleepSeconds'))} / "
              f"{minutos(dto.get('remSleepSeconds'))}")
        print(f"  Puntaje de sueño:   {puntaje}")
        if fin:
            print(f"  Despertaste:        {datetime.utcfromtimestamp(fin / 1000):%H:%M}")
        print(f"  Ventana confirmada: {dto.get('sleepWindowConfirmed')} "
              f"({dto.get('sleepWindowConfirmationType')})")
        if not dto.get("sleepTimeSeconds"):
            print("  → El sueño de anoche aún no está sincronizado.")

    print(f"\nConsultado a las {datetime.now():%H:%M:%S}. Respuestas completas en: {OUT_DIR}")


if __name__ == "__main__":
    main()
