def test_url_servicio(monkeypatch):
    from snooze.config import url_servicio

    monkeypatch.setenv("SERVICIO_URL", "https://servicio.example/")
    assert url_servicio() == "https://servicio.example"
    monkeypatch.delenv("SERVICIO_URL")
    assert url_servicio() == ""
