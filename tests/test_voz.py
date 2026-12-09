from datetime import date, timedelta
from itertools import pairwise

from snooze.voz import voz_del_dia

VOCES = ["Achernar", "Aoede", "Callirrhoe", "Despina", "Sulafat", "Zephyr"]


def test_misma_fecha_misma_voz():
    """Parte A (noche) y parte B (mañana) deben coincidir sin guardar estado."""
    d = date(2026, 12, 9)
    assert voz_del_dia(d, VOCES) == voz_del_dia(d, VOCES)


def test_nunca_repite_la_de_ayer():
    inicio = date(2026, 1, 1)
    dias = [voz_del_dia(inicio + timedelta(days=i), VOCES) for i in range(2000)]
    assert all(a != b for a, b in pairwise(dias))


def test_todas_salen_igual_de_seguido():
    """En cada bloque de len(VOCES) días suena cada voz exactamente una vez."""
    inicio = date(2026, 1, 1)
    n = len(VOCES)
    base = inicio.toordinal() - inicio.toordinal() % n  # inicio de bloque
    for bloque in range(50):
        d0 = date.fromordinal(base + bloque * n)
        semana = {voz_del_dia(d0 + timedelta(days=i), VOCES) for i in range(n)}
        assert semana == set(VOCES)


def test_resultado_es_una_de_las_opciones():
    assert voz_del_dia(date(2026, 12, 8), VOCES) in VOCES


def test_una_sola_voz():
    assert voz_del_dia(date(2026, 12, 8), ["Zephyr"]) == "Zephyr"


def test_dos_voces_alternan():
    inicio = date(2026, 1, 1)
    dias = [voz_del_dia(inicio + timedelta(days=i), ["Aoede", "Zephyr"]) for i in range(30)]
    assert all(a != b for a, b in pairwise(dias))
