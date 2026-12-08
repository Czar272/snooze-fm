"""Muestra lo que el colector de Garmin le pasaría al guion para una fecha.

Uso:  python scripts/ver_garmin.py [AAAA-MM-DD]   (por defecto hoy)
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snooze.colector_garmin import recolectar_parte_a, recolectar_sueno  # noqa: E402
from snooze.config import metas  # noqa: E402
from snooze.garmin import SesionGarmin  # noqa: E402

hoy = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
with SesionGarmin() as g:
    datos = {**recolectar_parte_a(g.api, hoy, metas()), "sueno": recolectar_sueno(g.api, hoy, metas())}
print(json.dumps(datos, indent=2, ensure_ascii=False))
