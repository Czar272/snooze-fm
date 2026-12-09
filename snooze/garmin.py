"""Sesión de Garmin con los tokens en el bucket privado.

El refresh token de Garmin rota en cada renovación, así que los tokens se bajan
del bucket privado al empezar y se vuelven a subir en cuanto cambian. Local y
Actions comparten ese mismo archivo para no invalidarse entre sí.

Si dos procesos renuevan a la vez (p. ej. medir_sueno de noche y la Action de las
2:17), gana el primero que sube: el segundo no pisa el archivo (escritura
condicional por versión) y, en sesiones largas, adopta los tokens del bucket.
"""

import hashlib
import shutil
import tempfile
from pathlib import Path

from snooze import almacen as _almacen

RUTA_TOKENS = "garmin/garmin_tokens.json"


def _huella(archivo: Path) -> str:
    return hashlib.sha256(archivo.read_bytes()).hexdigest()


class TokensCompartidos:
    """El archivo de tokens local y su copia en el bucket, sin pisarse entre procesos."""

    def __init__(self, archivo: Path, almacen=None, ruta: str = RUTA_TOKENS):
        self.archivo, self.ruta = archivo, ruta
        self.almacen = almacen or _almacen
        self.version = 0
        self.huella = None

    def bajar(self) -> bool:
        self.version = self.almacen.descargar_privado(self.ruta, self.archivo)
        if not self.version:
            return False
        self.huella = _huella(self.archivo)
        return True

    def subir_si_cambio(self) -> bool:
        """Sube los tokens locales si cambiaron. Si otro proceso subió unos en medio, no
        los pisa (los del bucket ganan). Devuelve True si subió."""
        huella = _huella(self.archivo)
        if huella == self.huella:
            return False
        try:
            self.version = self.almacen.subir_privado(
                self.archivo, self.ruta, si_version=self.version
            )
        except self.almacen.ConflictoDeVersion:
            print("⚠ Otro proceso renovó los tokens de Garmin; se conservan los del bucket")
            self.huella = huella  # no reintentar con estos
            return False
        self.huella = huella
        return True

    def hay_nuevos_en_bucket(self, destino: Path) -> bool:
        """Baja la copia del bucket a `destino` si es distinta de la local."""
        version = self.almacen.descargar_privado(self.ruta, destino)
        if not version or _huella(destino) == _huella(self.archivo):
            destino.unlink(missing_ok=True)
            return False
        self.version = version
        return True


class SesionGarmin:
    """Uso:  with SesionGarmin() as g:  g.api.get_stats(...); g.sincronizar()"""

    def __enter__(self) -> "SesionGarmin":
        self._dir = Path(tempfile.mkdtemp(prefix="garmin-"))
        self.tokens = TokensCompartidos(self._dir / "garmin_tokens.json")
        if not self.tokens.bajar():
            raise RuntimeError(
                f"No hay tokens de Garmin en el bucket privado ({RUTA_TOKENS}). "
                "Inicia sesión con scripts/prueba_garmin.py y súbelos."
            )
        self._login()
        return self

    def _login(self) -> None:
        from garminconnect import Garmin  # import tardío: los tests no lo necesitan

        self.api = Garmin()
        self.api.login(str(self._dir))  # renueva y reescribe el archivo si hace falta
        self.sincronizar()

    def sincronizar(self) -> None:
        """Sube los tokens si cambiaron. Llamar tras cada consulta en sesiones largas."""
        self.tokens.subir_si_cambio()

    def recargar_si_cambio(self) -> bool:
        """Para sesiones largas (medir_sueno): si otro proceso (p. ej. la Action nocturna)
        renovó los tokens y subió unos nuevos, usarlos en vez de los viejos, que ya no
        sirven para renovar (el refresh token rota). Devuelve True si recargó."""
        self.sincronizar()  # primero subir los propios, si cambiaron
        nuevo = self._dir / "garmin_tokens.bucket.json"
        if not self.tokens.hay_nuevos_en_bucket(nuevo):
            return False
        nuevo.replace(self.tokens.archivo)
        self.tokens.huella = _huella(self.tokens.archivo)
        self._login()
        return True

    def __exit__(self, *_exc) -> None:
        try:
            self.sincronizar()
        finally:
            shutil.rmtree(self._dir, ignore_errors=True)
