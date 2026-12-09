"""Memoria anti-repetición: qué canciones, chistes, efemérides, palabras y datos curiosos
ya salieron al aire, con su fecha.

Vive en el bucket privado (`memoria/memoria.json`), no en el repo: las Actions la leen y
escriben cada noche y cada mañana sin generar commits. Se poda a ~400 días (lo justo para
no repetir la efeméride del mismo día del año pasado).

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


class Memoria:
    def __init__(self, datos: dict | None = None):
        datos = datos or {}
        self.datos = {c: list(datos.get(c, [])) for c in CATEGORIAS}

    # --- bucket privado ---
    @classmethod
    def cargar(cls) -> "Memoria":
        from snooze import almacen  # import tardío: los tests no necesitan Google Cloud

        return cls(almacen.leer_json_privado(RUTA))

    def guardar(self, hoy: date | None = None) -> None:
        from snooze import almacen

        self.podar(hoy or date.today())
        almacen.escribir_json_privado(RUTA, self.datos)

    # --- lógica ---
    def registrar(self, categoria: str, dia: date, valor: dict) -> None:
        """Agrega lo que salió al aire. Si ya estaba registrado ese día (reintento), lo reemplaza."""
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
        """Voto vigente por canción ("up"/"down"): el último registrado manda."""
        vigentes = {}
        for e in sorted(self.datos["calificaciones"], key=lambda e: e["fecha"]):
            vigentes[e["id"]] = e["voto"]
        return vigentes

    def podar(self, hoy: date) -> None:
        limite = (hoy - timedelta(days=DIAS_A_GUARDAR)).isoformat()
        for c in CATEGORIAS:
            if c in SIN_PODAR:
                continue
            self.datos[c] = sorted(
                (e for e in self.datos[c] if e["fecha"] >= limite), key=lambda e: e["fecha"]
            )
