"""Sesión de Garmin con los tokens en el bucket privado.

El refresh token de Garmin rota en cada renovación, así que los tokens se bajan
del bucket privado al empezar y se vuelven a subir en cuanto cambian. Local y
Actions comparten ese mismo archivo para no invalidarse entre sí.
"""

import hashlib
import shutil
import tempfile
from pathlib import Path

from garminconnect import Garmin

from snooze import almacen

RUTA_TOKENS = "garmin/garmin_tokens.json"


class SesionGarmin:
    """Uso:  with SesionGarmin() as g:  g.api.get_stats(...); g.sincronizar()"""

    def __enter__(self) -> "SesionGarmin":
        self._dir = Path(tempfile.mkdtemp(prefix="garmin-"))
        self._archivo = self._dir / "garmin_tokens.json"
        if not almacen.descargar_privado(RUTA_TOKENS, self._archivo):
            raise RuntimeError(
                f"No hay tokens de Garmin en el bucket privado ({RUTA_TOKENS}). "
                "Inicia sesión con scripts/prueba_garmin.py y súbelos."
            )
        self._huella = self._leer_huella()
        self.api = Garmin()
        self.api.login(str(self._dir))  # renueva y reescribe el archivo si hace falta
        self.sincronizar()
        return self

    def _leer_huella(self) -> str:
        return hashlib.sha256(self._archivo.read_bytes()).hexdigest()

    def sincronizar(self) -> None:
        """Sube los tokens si cambiaron. Llamar tras cada consulta en sesiones largas."""
        huella = self._leer_huella()
        if huella != self._huella:
            almacen.subir_privado(self._archivo, RUTA_TOKENS)
            self._huella = huella

    def recargar_si_cambio(self) -> bool:
        """Para sesiones largas (medir_sueno): si otro proceso (p. ej. la Action nocturna)
        renovó los tokens y subió unos nuevos, usarlos en vez de los viejos, que ya no
        sirven para renovar (el refresh token rota). Devuelve True si recargó."""
        self.sincronizar()  # primero subir los propios, si cambiaron
        nuevo = self._dir / "garmin_tokens.bucket.json"
        if not almacen.descargar_privado(RUTA_TOKENS, nuevo):
            return False
        if hashlib.sha256(nuevo.read_bytes()).hexdigest() == self._huella:
            nuevo.unlink()
            return False
        nuevo.replace(self._archivo)
        self._huella = self._leer_huella()
        self.api = Garmin()
        self.api.login(str(self._dir))
        self.sincronizar()
        return True

    def __exit__(self, *_exc) -> None:
        try:
            self.sincronizar()
        finally:
            shutil.rmtree(self._dir, ignore_errors=True)
