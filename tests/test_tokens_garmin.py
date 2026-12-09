"""Los tokens de Garmin no se pisan entre procesos (medir_sueno vs. la Action)."""

from snooze.garmin import TokensCompartidos


class Conflicto(Exception):
    pass


class BucketFalso:
    ConflictoDeVersion = Conflicto

    def __init__(self, contenido: bytes | None):
        self.contenido, self.version = contenido, (1 if contenido else 0)

    def descargar_privado(self, ruta, destino):
        if self.contenido is None:
            return 0
        destino.write_bytes(self.contenido)
        return self.version

    def subir_privado(self, origen, ruta, si_version=None):
        if si_version is not None and si_version != self.version:
            raise Conflicto()
        self.contenido, self.version = origen.read_bytes(), self.version + 1
        return self.version


def test_sube_solo_si_cambiaron(tmp_path):
    bucket = BucketFalso(b"v1")
    t = TokensCompartidos(tmp_path / "t.json", bucket)
    assert t.bajar()
    assert not t.subir_si_cambio()  # sin cambios, no sube
    (tmp_path / "t.json").write_bytes(b"v2")  # Garmin renovó
    assert t.subir_si_cambio()
    assert bucket.contenido == b"v2"


def test_no_pisa_tokens_que_otro_subio(tmp_path):
    bucket = BucketFalso(b"v1")
    medir = TokensCompartidos(tmp_path / "a.json", bucket)
    accion = TokensCompartidos(tmp_path / "b.json", bucket)
    medir.bajar(), accion.bajar()
    (tmp_path / "b.json").write_bytes(b"de-la-action")
    assert accion.subir_si_cambio()  # la Action renovó y subió primero
    (tmp_path / "a.json").write_bytes(b"de-medir")
    assert not medir.subir_si_cambio()  # medir_sueno no la pisa
    assert bucket.contenido == b"de-la-action"
    nuevo = tmp_path / "nuevo.json"
    assert medir.hay_nuevos_en_bucket(nuevo)  # y en su siguiente vuelta los adopta
    assert nuevo.read_bytes() == b"de-la-action"


def test_sin_tokens_en_bucket(tmp_path):
    assert not TokensCompartidos(tmp_path / "t.json", BucketFalso(None)).bajar()
