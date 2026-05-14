import shutil

from peekaboo_linux.permissions import collect_permissions, detect_atspi_binding


def test_permissions_status_contains_required_checks(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}" if name in {"grim", "ydotool"} else None)

    status = collect_permissions()

    names = {check["name"] for check in status["checks"]}
    assert {"python", "at_spi", "screenshot_backend", "screen_backend", "portal", "ydotool", "input_ready"} <= names
    assert status["session_type"] in {"wayland", "x11", "unknown"}
    assert status["desktop"] in {"cosmic", "gnome", "generic"}
    assert "backends" in status
    assert "capabilities" in status


def test_detect_atspi_binding_accepts_gi_fallback(monkeypatch):
    def fake_find_spec(name):
        return object() if name == "gi" else None

    monkeypatch.setattr("importlib.util.find_spec", fake_find_spec)
    monkeypatch.setattr("peekaboo_linux.permissions._gi_atspi_importable", lambda: True)

    binding = detect_atspi_binding()

    assert binding["ok"] is True
    assert binding["binding"] == "gi.repository.Atspi"


def test_permissions_reports_gi_atspi_when_pyatspi_missing(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)

    def fake_find_spec(name):
        return object() if name == "gi" else None

    monkeypatch.setattr("importlib.util.find_spec", fake_find_spec)
    monkeypatch.setattr("peekaboo_linux.permissions._gi_atspi_importable", lambda: True)

    status = collect_permissions()

    at_spi = next(check for check in status["checks"] if check["name"] == "at_spi")
    assert at_spi["ok"] is True
    assert at_spi["message"] == "gi.repository.Atspi available"


def test_permissions_accepts_backend_override(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)

    status = collect_permissions(backend_override="x11")

    assert status["override"] == "x11"
    assert status["backends"]["capture"]["selected"] == "x11"
