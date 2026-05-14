import shutil

from peekaboo_linux.permissions import collect_permissions


def test_permissions_status_contains_required_checks(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}" if name in {"grim", "ydotool"} else None)

    status = collect_permissions()

    names = {check["name"] for check in status["checks"]}
    assert {"python", "at_spi", "screenshot_backend", "screen_backend", "portal", "ydotool", "input_ready"} <= names

