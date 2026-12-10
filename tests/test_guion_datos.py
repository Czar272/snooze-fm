from datetime import date, timedelta

from snooze.datos import dato_curioso_permitido, edicion, recientes_para_guion
from snooze.guion import ESQUEMA_PARTE_B, esquema_parte_a, instrucciones
from snooze.memoria import Memoria

HOY = date(2026, 12, 9)


def test_dato_curioso_maximo_dos_por_semana():
    m = Memoria()
    m.registrar("datos_curiosos", HOY - timedelta(days=1), {"texto": "uno"})
    m.registrar("datos_curiosos", HOY - timedelta(days=3), {"texto": "dos"})
    assert not any(dato_curioso_permitido(m, HOY + timedelta(days=i)) for i in range(3))


def test_dato_curioso_sale_algunos_dias():
    dias = [HOY + timedelta(days=i) for i in range(70)]
    permitidos = sum(dato_curioso_permitido(Memoria(), d) for d in dias)
    assert 10 <= permitidos <= 35  # ~30 % de los días sin historial
    assert dato_curioso_permitido(Memoria(), HOY) == dato_curioso_permitido(Memoria(), HOY)


def test_recientes_para_guion():
    m = Memoria()
    m.registrar("chistes", HOY - timedelta(days=2), {"texto": "mouse pun"})
    m.registrar("chistes", HOY - timedelta(days=40), {"texto": "viejo"})
    r = recientes_para_guion(m, HOY)
    assert r["recent_jokes"] == ["mouse pun"] and r["recent_facts"] == []


def test_esquemas():
    a = esquema_parte_a(["x1", "x2"])["schema"]
    assert a["properties"]["cancion_id"]["enum"] == ["x1", "x2"]
    assert set(a["required"]) == set(a["properties"]) and a["additionalProperties"] is False
    assert "enum" not in esquema_parte_a([])["schema"]["properties"]["cancion_id"]
    assert ESQUEMA_PARTE_B["schema"]["required"] == [
        "lineas",
        "inicio_musica",
        "cierre",
        "conclusion_sueno",
        "consejo",
        "chistes",
        "dato_curioso",
    ]


def test_instrucciones_tienen_las_reglas_clave():
    texto = instrucciones()
    for frase in ("Use only the data you are given", "Do not do your own math", "wordplay only"):
        assert frase in texto


def test_edicion():
    assert edicion(date(2026, 12, 14)) == "monday"
    assert edicion(date(2026, 12, 13)) == "sunday"
    assert edicion(date(2026, 12, 9)) == "regular"


def test_describir_error_sin_urls_secretas():
    from snooze.datos import describir_error

    e = ConnectionError(
        "400 Client Error for url: https://p123-caldav.icloud.com/published/2/SECRETO"
    )
    texto = describir_error(e)
    assert texto.startswith("ConnectionError: 400 Client Error")
    assert "SECRETO" not in texto and "icloud" not in texto
    assert describir_error(KeyError()) == "KeyError"


def test_terminar_en_rojo_solo_con_avisos():
    import pytest

    from snooze.programa import terminar

    terminar([])  # sin avisos: no sale
    with pytest.raises(SystemExit) as salida:
        terminar(["clima: Timeout"])
    assert salida.value.code == 1


def test_lineas_y_transcripcion():
    from snooze.guion import lineas_de, transcripcion, unir_secciones

    duo = {
        "tema": "clima",
        "lineas": [{"quien": "host", "texto": "Sunny."}, {"quien": "cohost", "texto": " "}],
    }
    viejo = {"tema": "saludo", "texto": "Hi."}
    assert lineas_de(duo) == [{"quien": "host", "texto": "Sunny."}]  # sin líneas vacías
    assert lineas_de(viejo) == [{"quien": "host", "texto": "Hi."}]
    assert unir_secciones([viejo, duo]) == "Hi. Sunny."
    lineas = [{"quien": "host", "texto": "Hi."}, {"quien": "cohost", "texto": "Yo."}]
    assert transcripcion(lineas, {"host": "Aoede", "cohost": "Charon"}) == "Aoede: Hi.\nCharon: Yo."
