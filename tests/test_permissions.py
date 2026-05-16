import shutil

import peekaboo_linux.backends.registry as registry
import peekaboo_linux.backends.input as input_backend
import peekaboo_linux.permissions as permissions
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


def test_permissions_input_ready_tracks_selected_gnome_backend(monkeypatch):
    monkeypatch.setattr(permissions, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(permissions, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(registry, "_available", lambda name: name in {"gdk", "gi.repository.Gio"})
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(permissions, "gnome_input_portal_status", lambda: {"configured": True, "path": "/state/gnome-input.json"})
    monkeypatch.setattr(permissions, "gnome_extension_status", lambda: {"dbus_ready": False})

    status = collect_permissions()

    assert status["backends"]["input"]["selected"] == "gnome-remote-desktop"
    assert status["backends"]["input"]["fallback_order"] == ["gnome-remote-desktop", "ydotool"]
    input_ready = next(check for check in status["checks"] if check["name"] == "input_ready")
    assert input_ready["ok"] is True
    assert input_ready["message"] == "gnome-remote-desktop restore token is configured"


def test_permissions_reports_gnome_portal_ydotool_and_extension_readiness(monkeypatch):
    monkeypatch.setattr(permissions, "detect_desktop", lambda: "gnome")
    monkeypatch.setattr(permissions, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(registry, "_available", lambda name: name in {"gdk", "gi.repository.Gio"})
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/ydotool" if name == "ydotool" else None)
    monkeypatch.setattr(input_backend, "_ydotoold_running", lambda: True, raising=False)
    monkeypatch.setattr(input_backend, "_uinput_available", lambda: False, raising=False)
    monkeypatch.setattr(permissions, "gnome_input_portal_status", lambda: {"configured": False, "path": "/state/gnome-input.json"})
    monkeypatch.setattr(permissions, "gnome_extension_status", lambda: {"dbus_ready": True})

    status = collect_permissions()

    assert status["gnome"]["input"]["fallback_order"] == ["gnome-remote-desktop", "ydotool"]
    assert status["gnome"]["input"]["portal_restore_token"] is False
    assert status["gnome"]["input"]["ydotool_fallback"] is True
    assert status["gnome"]["extension"]["dbus_ready"] is True
    checks = {check["name"]: check for check in status["checks"]}
    assert checks["gnome_input_portal_token"]["ok"] is False
    assert checks["gnome_input_ydotool_fallback"]["ok"] is True
    assert checks["gnome_extension_dbus"]["ok"] is True


def test_permissions_ydotool_input_ready_requires_configuration(monkeypatch):
    monkeypatch.setattr(permissions, "detect_desktop", lambda: "cosmic")
    monkeypatch.setattr(permissions, "detect_session_type", lambda: "wayland")
    monkeypatch.setattr(registry, "_available", lambda name: name == "ydotool")
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/ydotool" if name == "ydotool" else None)
    monkeypatch.setattr(input_backend, "_ydotoold_running", lambda: False, raising=False)
    monkeypatch.setattr(input_backend, "_uinput_available", lambda: False, raising=False)

    status = collect_permissions()

    assert status["backends"]["input"]["selected"] == "ydotool"
    input_ready = next(check for check in status["checks"] if check["name"] == "input_ready")
    assert input_ready["ok"] is False
    assert "ydotoold" in input_ready["message"]
