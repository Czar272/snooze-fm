"""Fase 0 — prueba de garminconnect.

Inicia sesión en Garmin Connect, lee lo que snooze-fm necesita y lo muestra:
  - Ayer: pasos (y meta), calorías activas/totales, minutos de intensidad, actividades
  - Anoche: sueño (duración, puntaje, hora de despertar y si ya está "confirmado")

La primera vez pide correo, contraseña y (si aplica) el código MFA.
Después guarda tokens en ~/.garminconnect/ y ya no pide nada.
Las respuestas completas quedan en out/garmin/ (ignorado por git) para revisarlas.

OJO: para el uso diario, los tokens viven en el bucket privado (snooze/garmin.py).
Este script solo hace falta para el primer inicio de sesión o si Garmin pide
volver a entrar; tras un login con contraseña sube los tokens nuevos al bucket.

Uso:  python scripts/prueba_garmin.py
"""

import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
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
    # Con tokenstore + credenciales, garminconnect >= 0.3 hace login y guarda los tokens.
    api.login(TOKENSTORE)
    api.client.dump(TOKENSTORE)  # explícito: si falla, que se vea el error
    print(f"✔ Sesión iniciada. Tokens guardados en {TOKENSTORE}")
    try:  # el programa usa la copia del bucket privado: reemplazarla por la nueva
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from snooze import almacen
        from snooze.garmin import RUTA_TOKENS
        almacen.subir_privado(Path(TOKENSTORE) / "garmin_tokens.json", RUTA_TOKENS)
        print("✔ Tokens subidos al bucket privado (los usan las Actions)")
    except Exception as e:  # noqa: BLE001
        print(f"⚠ No se pudieron subir al bucket privado ({type(e).__name__}): súbelos a mano")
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

    # --- Diagnóstico: ¿el reloj está sincronizando? ---
    print("\n=== Reloj y sincronización ===")
    disp = intentar("último dispositivo", api.get_device_last_used)
    if disp:
        guardar("dispositivo", disp)
        print(f"  Último dispositivo: {disp.get('lastUsedDeviceName')} · "
              f"última sincronización: {disp.get('lastUsedDeviceUploadTime')}")
    pasos7 = intentar("pasos de 7 días",
                      lambda: api.get_daily_steps((hoy - timedelta(days=7)).isoformat(),
                                                  hoy.isoformat()))
    if pasos7:
        guardar("pasos_7dias", pasos7)
        for d in pasos7:
            print(f"  {d.get('calendarDate')}: {d.get('totalSteps')} pasos "
                  f"(meta {d.get('stepGoal')})")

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
        if fin:  # marca "local" codificada como si fuera UTC
            print(f"  Despertaste:        "
                  f"{datetime.fromtimestamp(fin / 1000, tz=timezone.utc):%H:%M}")
        print(f"  Ventana confirmada: {dto.get('sleepWindowConfirmed')} "
              f"({dto.get('sleepWindowConfirmationType')})")
        if not dto.get("sleepTimeSeconds"):
            print("  → El sueño de anoche aún no está sincronizado.")

    # --- Metas que expone Garmin Connect (para definir metas.yaml) ---
    print("\n=== Metas en Garmin Connect ===")
    consultas = {
        "metas_efectivas": lambda: api.get_effective_goals(hoy.isoformat()),
        "metas_usuario": api.get_user_goals,
        "meta_pasos": lambda: api.get_steps_goal(hoy.isoformat()),
        "metas_activas": lambda: api.get_goals("active"),
        "intensidad_semanal": lambda: api.get_weekly_intensity_minutes(
            (hoy - timedelta(days=28)).isoformat(), hoy.isoformat()),
    }
    for nombre, fn in consultas.items():
        datos = intentar(nombre, fn)
        if datos is not None:
            guardar(nombre, datos)
            resumen = json.dumps(datos, ensure_ascii=False, default=str)
            print(f"  {nombre}: {resumen[:300]}{'…' if len(resumen) > 300 else ''}")

    print(f"\nConsultado a las {datetime.now():%H:%M:%S}. Respuestas completas en: {OUT_DIR}")


if __name__ == "__main__":
    main()
