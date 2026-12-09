"""Memoria anti-repetición: qué canciones, chistes, efemérides, palabras y datos curiosos
ya salieron al aire, con su fecha.

Vive en el bucket privado (`memoria/memoria.json`), no en el repo: las Actions la leen y
escriben cada noche y cada mañana sin generar commits. Se poda a ~400 días (lo justo para
no repetir la efeméride del mismo día del año pasado).

Varias Actions la escriben (parte A, parte B, calificar) y no se esperan entre sí: cada
una guarda solo si nadie escribió desde que la leyó; si alguien sí, la vuelve a leer,
reaplica sus cambios encima y reintenta. Si al arrancar no se puede leer, el programa
sale igual con una memoria vacía, pero esa memoria no se guarda (no pisa la buena).

Uso:
    m = Memoria.cargar()
    m.recientes("canciones", dias=30, hoy=hoy)
    m.registrar("canciones", hoy, {"id": "...", "titulo": "...", "artista": "..."})
    m.guardar()
"""

from datetime import date, timedelta

RUTA = "memoria/memoria.json"
CATEGORIAS = ("canciones", "chistes", "efemerides", "palabras", "datos_curiosos", "calificaciones")
SIN_PODAR = ("calificaciones",)  # 👍/👎: valen para siempre
DIAS_A_GUARDAR = 400


INTENTOS_AL_GUARDAR = 5


def _almacen():
    from snooze import almacen  # import tardío: los tests no necesitan Google Cloud

    return almacen


class Memoria:
    def __init__(self, datos: dict | None = None, version: int | None = None):
        datos = datos or {}
        self.datos = {c: list(datos.get(c, [])) for c in CATEGORIAS}
        self.version = version  # generation en el bucket; None = no se sabe → no guardar
        self._cambios: list[tuple[str, date, dict]] = []

    # --- bucket privado ---
    @classmethod
    def cargar(cls, almacen=None) -> "Memoria":
        almacen = almacen or _almacen()
        try:
            datos, version = almacen.leer_json_privado_con_version(RUTA)
        except Exception as e:  # noqa: BLE001 — sin memoria el programa sale igual
            print(f"⚠ No se pudo leer la memoria ({type(e).__name__}): se usa vacía y no se guarda")
            return cls()
        return cls(datos, version)

    def guardar(self, hoy: date | None = None, almacen=None) -> bool:
        """Guarda sin pisar lo que otra Action escribió en medio. Devuelve si guardó."""
        almacen = almacen or _almacen()
        hoy = hoy or date.today()
        if self.version is None:
            print("⚠ La memoria no se leyó bien al arrancar: no se guarda para no pisarla")
            return False
        for _ in range(INTENTOS_AL_GUARDAR):
            self.podar(hoy)
            try:
                almacen.escribir_json_privado(RUTA, self.datos, si_version=self.version)
                return True
            except almacen.ConflictoDeVersion:
                datos, self.version = almacen.leer_json_privado_con_version(RUTA)
                self.datos = Memoria(datos).datos
                for categoria, dia, valor in self._cambios:
                    self._aplicar(categoria, dia, valor)
        raise RuntimeError("La memoria cambió demasiadas veces seguidas; no se pudo guardar")

    # --- lógica ---
    def registrar(self, categoria: str, dia: date, valor: dict) -> None:
        """Agrega lo que salió al aire. Si ya estaba registrado ese día (reintento), lo reemplaza."""
        self._aplicar(categoria, dia, valor)
        self._cambios.append((categoria, dia, valor))

    def _aplicar(self, categoria: str, dia: date, valor: dict) -> None:
        entradas = self.datos[categoria]
        clave = valor.get("id") or valor.get("texto")
        entradas[:] = [
            e
            for e in entradas
            if not (e["fecha"] == dia.isoformat() and (e.get("id") or e.get("texto")) == clave)
        ]
        entradas.append({"fecha": dia.isoformat(), **valor})

    def recientes(self, categoria: str, dias: int, hoy: date) -> list[dict]:
        """Entradas de los últimos `dias` días antes de hoy (hoy no cuenta: permite regenerar)."""
        desde = (hoy - timedelta(days=dias)).isoformat()
        return [e for e in self.datos[categoria] if desde <= e["fecha"] < hoy.isoformat()]

    def ultima_vez(self, categoria: str, id_: str) -> str | None:
        fechas = [e["fecha"] for e in self.datos[categoria] if e.get("id") == id_]
        return max(fechas) if fechas else None

    def votos(self) -> dict[str, str]:
        """Voto vigente por canción ("down" / "up" / "favorita"): manda el último que se
        emitió (`votado`, hora del voto), no el del programa más reciente; así se puede
        cambiar de opinión sobre una canción vieja desde el historial. Si el último es
        "ninguno" (quitó el voto), la canción no aparece: vuelve a ser normal."""
        vigentes = {}
        orden = sorted(self.datos["calificaciones"], key=lambda e: e.get("votado") or e["fecha"])
        for e in orden:
            vigentes[e["id"]] = e["voto"]
        return {i: v for i, v in vigentes.items() if v != "ninguno"}

    def podar(self, hoy: date) -> None:
        limite = (hoy - timedelta(days=DIAS_A_GUARDAR)).isoformat()
        for c in CATEGORIAS:
            if c in SIN_PODAR:
                continue
            self.datos[c] = sorted(
                (e for e in self.datos[c] if e["fecha"] >= limite), key=lambda e: e["fecha"]
            )
